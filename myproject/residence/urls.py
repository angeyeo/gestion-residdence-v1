from django.urls import path
from . import views

urlpatterns = [
    # Authentification
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Clients
    path('clients/', views.liste_clients, name='liste_clients'),
    path('clients/nouveau/', views.nouveau_client, name='nouveau_client'),
    path('clients/<int:pk>/modifier/', views.modifier_client, name='modifier_client'),
    path('clients/<int:pk>/supprimer/', views.supprimer_client, name='supprimer_client'),
    
    # Chambres
    path('chambres/', views.liste_chambres, name='liste_chambres'),
    path('chambres/nouvelle/', views.nouvelle_chambre, name='nouvelle_chambre'),
    path('chambres/<int:pk>/modifier/', views.modifier_chambre, name='modifier_chambre'),
    path('chambres/<int:pk>/supprimer/', views.supprimer_chambre, name='supprimer_chambre'),
    
    # Réservations
    path('reservations/', views.liste_reservations, name='liste_reservations'),
    path('reservations/nouvelle/', views.nouvelle_reservation, name='nouvelle_reservation'),
    path('reservations/<int:pk>/', views.detail_reservation, name='detail_reservation'),
    path('reservations/<int:pk>/checkout/', views.checkout_reservation, name='checkout_reservation'),
    path('reservations/<int:pk>/paiement/', views.enregistrer_paiement, name='enregistrer_paiement'),
    
    # Caisse
    path('caisse/', views.caisse, name='caisse'),
    path('caisse/nouveau/', views.nouveau_mouvement, name='nouveau_mouvement'),
    
    # AJAX
    path('api/calculer-prix/', views.calculer_prix, name='calculer_prix'),
]