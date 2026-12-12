"""A API responde sempre em JSON, mesmo em erros que o DRF não apanha.

Sem isto, um erro inesperado (base de dados em baixo, bug) ou um endereço
inexistente devolve a página HTML do Django, e a app só vê
"JSON Parse error". O erro completo continua a ir para o log.
"""

import logging

from django.http import JsonResponse

logger = logging.getLogger("solvo.api")


class ApiJsonErrorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    @staticmethod
    def _is_api(request):
        return request.path.startswith("/api/")

    def __call__(self, request):
        response = self.get_response(request)
        if (
            self._is_api(request)
            and response.status_code == 404
            and "json" not in response.get("Content-Type", "")
        ):
            return JsonResponse({"detail": "Endereço não encontrado."}, status=404)
        return response

    def process_exception(self, request, exception):
        if not self._is_api(request):
            return None
        logger.exception("Erro não tratado em %s %s", request.method, request.path)
        return JsonResponse(
            {"detail": "O servidor teve um problema. Tenta outra vez dentro de momentos."},
            status=500,
        )
