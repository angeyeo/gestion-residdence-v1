from .models import Reservation
import datetime

 date = datetime
#  Signal pour mettre à jour le statut de la chambre
from django.db.models.signals import post_save, post_delete
def update_chambre_status(sender, instance, **kwargs):
    # Si date_arrivée ≤ aujourd’hui ≤ date_départ → occupée
    today = date.today()
    if instance.date_arrivee <= today <= instance.date_depart:
        instance.chambre.statut = 'occupee'
    else:
        # Vérifier s’il y a d’autres réservations en cours
        reservations_en_cours = Reservation.objects.filter(
            chambre=instance.chambre,
            date_arrivee__lte=today,
            date_depart__gte=today
        ).exclude(pk=instance.pk)
        if reservations_en_cours.exists():
            instance.chambre.statut = 'occupee'
        else:
            instance.chambre.statut = 'libre'
    instance.chambre.save()
post_save.connect(update_chambre_status, sender=Reservation)