from django.urls import path
from django.views.generic import TemplateView


def page(template):
    """Дайын HTML шаблонды көрсететін view жасайды."""
    return TemplateView.as_view(template_name=f"web/{template}")


urlpatterns = [
    path("", page("index.html")),
    path("login/", page("login.html")),
    path("register/", page("register.html")),
    path("profile/", page("profile.html")),
    path("parcels/new/", page("parcel_new.html")),
    path("parcels/<int:pk>/", page("parcel_detail.html")),
    path("my/parcels/", page("my_parcels.html")),
    path("trips/", page("trips.html")),
    path("trips/new/", page("trip_new.html")),
    path("deliveries/<int:pk>/", page("delivery_detail.html")),
    path("my/deliveries/", page("my_deliveries.html")),
]