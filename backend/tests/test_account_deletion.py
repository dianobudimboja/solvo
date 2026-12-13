import re

from django.contrib.admin.sites import AdminSite
from django.core.exceptions import ValidationError
from django.test import Client, RequestFactory, TestCase

from apps.accounts.models import User
from apps.core.admin import AccountDeletionRequestAdmin
from apps.core.models import AccountDeletionRequest


def _normalize_csrf(html: str) -> str:
    return re.sub(
        r'name="csrfmiddlewaretoken" value="[^"]+"',
        'name="csrfmiddlewaretoken" value="CSRF"',
        html,
    )


class AccountDeletionPageTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_get_eliminar_conta_is_public_and_responsive(self):
        response = self.client.get("/eliminar-conta/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("Eliminação de Conta do Solvo", html)
        self.assertIn('name="csrfmiddlewaretoken"', html)
        self.assertIn('name="identifier"', html)
        self.assertIn('name="confirm_request"', html)
        self.assertIn("/privacidade/", html)
        self.assertIn("Validação de identidade", html)

    def test_privacidade_remains_accessible(self):
        response = self.client.get("/privacidade/")
        self.assertEqual(response.status_code, 200)

    def test_post_email_creates_pending_request_without_deleting_user(self):
        user = User.objects.create_user(email="ana@exemplo.ao", name="Ana")

        response = self.client.post(
            "/eliminar-conta/",
            {
                "identifier": "  Ana@Exemplo.AO ",
                "reason": "Já não uso a aplicação.",
                "confirm_request": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("Pedido de eliminação recebido", html)
        self.assertIn("A sua conta e os seus dados ainda não foram eliminados.", html)
        self.assertIn("ana@exemplo.ao", html)

        user.refresh_from_db()
        self.assertTrue(user.is_active)

        req = AccountDeletionRequest.objects.get()
        self.assertEqual(req.identifier_type, AccountDeletionRequest.IdentifierType.EMAIL)
        self.assertEqual(req.identifier, "ana@exemplo.ao")
        self.assertEqual(req.status, AccountDeletionRequest.Status.PENDING_VERIFICATION)
        self.assertTrue(req.reference_code.startswith("DEL-"))

    def test_post_phone_normalizes_angolan_number(self):
        user = User.objects.create_user(phone="923456789", name="João")

        response = self.client.post(
            "/eliminar-conta/",
            {"identifier": "923 456 789", "confirm_request": "on"},
        )
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("+244923456789", html)
        self.assertIn("Pedido de eliminação recebido", html)

        user.refresh_from_db()
        self.assertTrue(user.is_active)

        req = AccountDeletionRequest.objects.get()
        self.assertEqual(req.identifier_type, AccountDeletionRequest.IdentifierType.PHONE)
        self.assertEqual(req.identifier, "+244923456789")

    def test_anti_enumeration_identical_response_for_existing_and_nonexistent(self):
        User.objects.create_user(email="existe@exemplo.ao", name="Existente")

        r_existing = self.client.post(
            "/eliminar-conta/",
            {"identifier": "existe@exemplo.ao", "confirm_request": "on"},
        )
        AccountDeletionRequest.objects.all().delete()
        User.objects.all().delete()
        r_missing = self.client.post(
            "/eliminar-conta/",
            {"identifier": "existe@exemplo.ao", "confirm_request": "on"},
        )
        # Seja conta existente ou inexistente, a resposta HTTP é exactamente igual.
        self.assertEqual(r_existing.status_code, 200)
        self.assertEqual(r_missing.status_code, 200)
        self.assertEqual(
            _normalize_csrf(r_existing.content.decode()),
            _normalize_csrf(r_missing.content.decode()),
        )

    def test_duplicate_open_request_is_deduplicated_without_leaking(self):
        first = self.client.post(
            "/eliminar-conta/",
            {"identifier": "923111222", "confirm_request": "on"},
        )
        second = self.client.post(
            "/eliminar-conta/",
            {"identifier": "+244923111222", "confirm_request": "on"},
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(
            _normalize_csrf(first.content.decode()),
            _normalize_csrf(second.content.decode()),
        )
        self.assertEqual(AccountDeletionRequest.objects.count(), 1)

    def test_invalid_identifier_or_missing_confirmation_rejected(self):
        r_bad_id = self.client.post(
            "/eliminar-conta/",
            {"identifier": "12345", "confirm_request": "on"},
        )
        self.assertEqual(r_bad_id.status_code, 200)
        self.assertIn("número móvel angolano válido", r_bad_id.content.decode())
        self.assertEqual(AccountDeletionRequest.objects.count(), 0)

        r_no_confirm = self.client.post(
            "/eliminar-conta/",
            {"identifier": "ana@exemplo.ao"},
        )
        self.assertEqual(r_no_confirm.status_code, 200)
        self.assertIn("identidade será validada", r_no_confirm.content.decode())
        self.assertEqual(AccountDeletionRequest.objects.count(), 0)

    def test_cannot_complete_deletion_without_identity_verification(self):
        req = AccountDeletionRequest.objects.create(
            identifier_type=AccountDeletionRequest.IdentifierType.EMAIL,
            identifier="ana@exemplo.ao",
        )
        with self.assertRaises(ValidationError):
            req.mark_completed()

        req.status = AccountDeletionRequest.Status.COMPLETED
        with self.assertRaises(ValidationError):
            req.full_clean()

        req.status = AccountDeletionRequest.Status.PENDING_VERIFICATION
        req.mark_identity_verified(method="Confirmação por email")
        self.assertEqual(req.status, AccountDeletionRequest.Status.IDENTITY_VERIFIED)
        self.assertIsNotNone(req.verified_at)

        req.mark_completed()
        self.assertEqual(req.status, AccountDeletionRequest.Status.COMPLETED)
        self.assertIsNotNone(req.processed_at)

    def test_admin_actions_and_matched_account(self):
        user = User.objects.create_user(phone="923777888", name="Carlos")
        req_phone = AccountDeletionRequest.objects.create(
            identifier_type=AccountDeletionRequest.IdentifierType.PHONE,
            identifier="+244923777888",
        )
        req_unknown = AccountDeletionRequest.objects.create(
            identifier_type=AccountDeletionRequest.IdentifierType.EMAIL,
            identifier="naoexiste@exemplo.ao",
        )

        model_admin = AccountDeletionRequestAdmin(AccountDeletionRequest, AdminSite())
        self.assertIn(f"#{user.pk}", model_admin.matched_account(req_phone))
        self.assertEqual(model_admin.matched_account(req_unknown), "Sem conta correspondente")

        staff = User.objects.create_superuser(phone="923000001", password="secret")
        request = RequestFactory().post("/admin/")
        request.user = staff
        # Sem validar identidade, mark_completed não conclui.
        messages_seen = []
        model_admin.message_user = lambda req, msg, level=None: messages_seen.append(msg)
        model_admin.mark_completed(request, AccountDeletionRequest.objects.filter(pk=req_phone.pk))
        req_phone.refresh_from_db()
        self.assertEqual(req_phone.status, AccountDeletionRequest.Status.PENDING_VERIFICATION)

        model_admin.mark_identity_verified(
            request, AccountDeletionRequest.objects.filter(pk=req_phone.pk)
        )
        req_phone.refresh_from_db()
        self.assertEqual(req_phone.status, AccountDeletionRequest.Status.IDENTITY_VERIFIED)

        model_admin.mark_completed(request, AccountDeletionRequest.objects.filter(pk=req_phone.pk))
        req_phone.refresh_from_db()
        self.assertEqual(req_phone.status, AccountDeletionRequest.Status.COMPLETED)
