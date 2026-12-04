from django.conf import settings


def ambiente_info(request):
    return {
        "TITULO_PREFIXO": "[DEV] " if settings.DEBUG else "",
        "FAVICON_FILE": "favicon-dev.svg" if settings.DEBUG else "favicon-prod.svg",
    }
