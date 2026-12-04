from django.conf import settings


def ambiente_info(request):
    return {
        "TITULO_PREFIXO": "[DEV] " if settings.DEBUG else "",
    }