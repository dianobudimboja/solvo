from django.conf import settings
from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.images import process_profile_image, replace_image

from .email_otp import EmailError, send_email_code
from .models import OTPCode, User
from .serializers import OTPRequestSerializer, OTPVerifySerializer, UserSerializer
from .sms import SMSError, send_sms


class OTPRequestView(APIView):
    serializer_class = OTPRequestSerializer
    """Envia um código de 6 dígitos por SMS ou por email. Serve para registo e login."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_request"

    @extend_schema(request=OTPRequestSerializer, responses={202: None})
    def post(self, request):
        serializer = OTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data.get("phone", "")
        email = serializer.validated_data.get("email", "")

        if OTPCode.recent_count(phone, email) >= settings.OTP_MAX_PER_WINDOW:
            return Response(
                {"detail": "Pediste vários códigos seguidos. Espera alguns minutos."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        # Números de demonstração (revisão da Google Play / Apple, testes):
        # código fixo, sem SMS. Só os números listados em OTP_FIXED_CODES.
        fixed = settings.OTP_FIXED_CODES.get(phone) if phone else None
        otp, code = OTPCode.issue(phone, code=fixed, email=email)
        if fixed:
            return Response({"detail": "Código enviado."}, status=status.HTTP_202_ACCEPTED)
        try:
            if email:
                send_email_code(email, code)
            else:
                send_sms(phone, f"Solvo: o teu código é {code}. Expira em 5 minutos.")
        except (SMSError, EmailError) as exc:
            otp.delete()  # não conta para o limite um código que nunca chegou
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({"detail": "Código enviado."}, status=status.HTTP_202_ACCEPTED)


class OTPVerifyView(APIView):
    serializer_class = OTPVerifySerializer
    """Confirma o código e devolve tokens JWT. Cria a conta se não existir."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_verify"

    @extend_schema(request=OTPVerifySerializer)
    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data.get("phone", "")
        email = serializer.validated_data.get("email", "")
        code = serializer.validated_data["code"]

        otp = OTPCode.latest_open(phone, email)
        if otp is None or not otp.verify(code):
            return Response(
                {"detail": "Código inválido ou expirado."}, status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            if email:
                user, created = User.objects.get_or_create(email=email)
                if not user.is_email_verified:
                    user.is_email_verified = True
                    user.save(update_fields=["is_email_verified"])
            else:
                user, created = User.objects.get_or_create(phone=phone)
                if not user.is_phone_verified:
                    user.is_phone_verified = True
                    user.save(update_fields=["is_phone_verified"])
        if not user.is_active:
            return Response({"detail": "Conta suspensa."}, status=status.HTTP_403_FORBIDDEN)

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "is_new": created,
                "user": UserSerializer(user, context={"request": request}).data,
            }
        )


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class ImageUploadSerializer(serializers.Serializer):
    image = serializers.FileField()


class MyAvatarView(APIView):
    """PUT: nova foto de perfil (multipart, campo `image`). DELETE: remove."""

    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "image_upload"

    @extend_schema(request={"multipart/form-data": ImageUploadSerializer}, responses=UserSerializer)
    def put(self, request):
        clean = process_profile_image(request.FILES.get("image"), mode="avatar")
        replace_image(request.user, "avatar", clean)
        return Response(UserSerializer(request.user, context={"request": request}).data)

    post = put  # alguns clientes móveis só enviam multipart por POST

    @extend_schema(request=None, responses=UserSerializer)
    def delete(self, request):
        replace_image(request.user, "avatar", None)
        return Response(UserSerializer(request.user, context={"request": request}).data)
