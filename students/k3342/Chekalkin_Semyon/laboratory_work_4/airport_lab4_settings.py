from airport_project.settings import *  # noqa: F403

# ЛР4 использует API ЛР3 с отдельными настройками для клиента Vue.
INSTALLED_APPS = [*INSTALLED_APPS, "corsheaders"]  # noqa: F405
MIDDLEWARE = ["corsheaders.middleware.CorsMiddleware", *MIDDLEWARE]  # noqa: F405

CORS_ALLOWED_ORIGINS = [
    "http://127.0.0.1:5173",
]

DJOSER = {
    "SERIALIZERS": {
        "current_user": "airport_lab4_serializers.CurrentUserSerializer",
    },
}
