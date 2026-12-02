from django.urls import path

from . import views

urlpatterns = [
    # Қалалар
    path("cities/", views.CityListView.as_view(), name="city-list"),
    path("cities/<int:pk>/parcels/", views.CityParcelListView.as_view(), name="city-parcels"),
    # Жолдамалар
    path("parcels/", views.ParcelListCreateView.as_view(), name="parcel-list"),
    path("parcels/<int:pk>/", views.ParcelDetailView.as_view(), name="parcel-detail"),
    path("parcels/<int:pk>/accept/", views.ParcelAcceptView.as_view(), name="parcel-accept"),
    path("parcels/<int:pk>/offers/", views.ParcelOfferListCreateView.as_view(), name="parcel-offers"),
    # Баға ұсыныстары
    path("offers/", views.OfferListView.as_view(), name="offer-list"),
    path("offers/<int:pk>/accept/", views.OfferAcceptView.as_view(), name="offer-accept"),
    path("offers/<int:pk>/reject/", views.OfferRejectView.as_view(), name="offer-reject"),
    # Сапарлар
    path("trips/", views.TripListCreateView.as_view(), name="trip-list"),
    path("trips/<int:pk>/", views.TripDetailView.as_view(), name="trip-detail"),
    path("trips/<int:pk>/stops/", views.TripStopListCreateView.as_view(), name="trip-stops"),
    # Жеткізулер
    path("deliveries/", views.DeliveryListView.as_view(), name="delivery-list"),
    path("deliveries/<int:pk>/", views.DeliveryDetailView.as_view(), name="delivery-detail"),
    path("deliveries/<int:pk>/pickup/", views.DeliveryPickupView.as_view(), name="delivery-pickup"),
    path("deliveries/<int:pk>/deliver/", views.DeliveryDeliverView.as_view(), name="delivery-deliver"),
    # 13Б: төлем имитациясы және курьер орналасуы
    path("deliveries/<int:pk>/pay/", views.DeliveryPayView.as_view(), name="delivery-pay"),
    path("deliveries/<int:pk>/confirm/", views.DeliveryConfirmView.as_view(), name="delivery-confirm"),
    path("deliveries/<int:pk>/location/", views.DeliveryLocationView.as_view(), name="delivery-location"),
]