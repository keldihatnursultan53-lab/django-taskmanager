from rest_framework.views import exception_handler

DEFAULT_VALIDATION_MESSAGE = "Деректер дұрыс емес."


def api_exception_handler(exc, context):
    """Барлық API қателерін бір форматқа келтіреді:
    {"status": <код>, "message": "<мәтін>", "errors": {<өріс>: [<хабарлама>, ...]}}
    """
    response = exception_handler(exc, context)
    if response is None:
        return None  # күтпеген (500) қателерді Django өзі өңдейді

    data = response.data
    status_code = response.status_code
    errors = {}

    if status_code == 400:
        if isinstance(data, dict) and set(data.keys()) == {"detail"}:
            message = str(data["detail"])
        elif isinstance(data, dict):
            message = DEFAULT_VALIDATION_MESSAGE
            errors = data
        elif isinstance(data, list) and data:
            message = str(data[0])
        else:
            message = DEFAULT_VALIDATION_MESSAGE
    elif status_code == 404:
        message = "Жазба табылмады."
    elif isinstance(data, dict):
        message = str(data.get("detail", "Қате."))
    else:
        message = str(data)

    response.data = {"status": status_code, "message": message, "errors": errors}
    return response