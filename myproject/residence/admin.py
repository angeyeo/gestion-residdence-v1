from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Sum
from .models import Client, Chambre, Reservation, MouvementCaisse


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    """Configuration de l'admin pour les clients"""
    
    list_display = [
        'nom_complet',
        'numero_telephone',
        'numero_cni',
        'afficher_nb_reservations',
        'date_inscription'
    ]
    
    list_filter = ['date_inscription']
    
    search_fields = [
        'nom_complet',
        'numero_telephone',
        'numero_cni',
       
    ]
    
    readonly_fields = ['date_inscription']
    
    fieldsets = (
        ('Informations personnelles', {
            'fields': ('nom_complet', 'numero_telephone', 'numero_cni')
        }),
        ('Informations système', {
            'fields': ('date_inscription',),
            'classes': ('collapse',)
        }),
    )
    
    def afficher_nb_reservations(self, obj):
        """Affiche le nombre de réservations du client"""
        count = obj.nombre_reservations()
        return format_html(
            '<span style="background-color: #007bff; color: white; padding: 3px 8px; border-radius: 3px;">{}</span>',
            count
        )
    afficher_nb_reservations.short_description = 'Nb réservations'


@admin.register(Chambre)
class ChambreAdmin(admin.ModelAdmin):
    """Configuration de l'admin pour les chambres"""
    
    list_display = [
        'numero',
        'type_chambre',
        'afficher_prix',
        'afficher_statut',
        'date_creation'
    ]
    
    list_filter = ['statut', 'type_chambre', 'date_creation']
    
    search_fields = ['numero', 'type_chambre']
    
    readonly_fields = ['date_creation', 'date_modification']
    
    fieldsets = (
        ('Informations de la chambre', {
            'fields': ('numero', 'type_chambre', 'prix_journalier', 'description')
        }),
        ('Statut', {
            'fields': ('statut',)
        }),
        ('Informations système', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',)
        }),
    )
    
    def afficher_prix(self, obj):
        """Affiche le prix formaté"""
        return format_html(
            '<strong>{} FCFA</strong>',
            f'{obj.prix_journalier:,.0f}'
        )
    afficher_prix.short_description = 'Prix/jour'
    
    def afficher_statut(self, obj):
        """Affiche le statut avec couleur"""
        colors = {
            'libre': '#28a745',
            'occupee': '#dc3545',
            'maintenance': '#ffc107'
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px; font-weight: bold;">{}</span>',
            colors.get(obj.statut, '#6c757d'),
            obj.get_statut_display()
        )
    afficher_statut.short_description = 'Statut'
    
    actions = ['marquer_libre', 'marquer_occupee', 'marquer_maintenance']
    
    def marquer_libre(self, request, queryset):
        """Action pour marquer les chambres comme libres"""
        updated = queryset.update(statut='libre')
        self.message_user(request, f'{updated} chambre(s) marquée(s) comme libre(s)')
    marquer_libre.short_description = "Marquer comme Libre"
    
    def marquer_occupee(self, request, queryset):
        """Action pour marquer les chambres comme occupées"""
        updated = queryset.update(statut='occupee')
        self.message_user(request, f'{updated} chambre(s) marquée(s) comme occupée(s)')
    marquer_occupee.short_description = "Marquer comme Occupée"
    
    def marquer_maintenance(self, request, queryset):
        """Action pour marquer les chambres en maintenance"""
        updated = queryset.update(statut='maintenance')
        self.message_user(request, f'{updated} chambre(s) marquée(s) en maintenance')
    marquer_maintenance.short_description = "Marquer en Maintenance"


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    """Configuration de l'admin pour les réservations"""
    
    list_display = [
        'id',
        'afficher_client',
        'afficher_chambre',
        'date_arrivee',
        'date_depart',
        'nombre_jours',
        'afficher_prix_total',
        'afficher_montant_verse',
        'afficher_montant_restant',
        'afficher_statut_paiement',
        'afficher_statut_reservation',
    ]
    
    list_filter = [
        'statut_paiement',
        'statut_reservation',
        'date_arrivee',
        'date_creation',
        'chambre'
    ]
    
    search_fields = [
        'client__nom_complet',
        'client__numero_telephone',
        'chambre__numero'
    ]
    
    readonly_fields = [
        'nombre_jours',
        'prix_total',
        'montant_restant',
        'statut_paiement',
        'date_creation',
        'date_modification'
    ]
    
    autocomplete_fields = ['client', 'chambre']
    
    fieldsets = (
        ('Réservation', {
            'fields': ('client', 'chambre')
        }),
        ('Dates', {
            'fields': ('date_arrivee', 'date_depart', 'nombre_jours')
        }),
        ('Paiement', {
            'fields': (
                'prix_total',
                'montant_verse',
                'montant_restant',
                'statut_paiement'
            )
        }),
        ('Statut', {
            'fields': ('statut_reservation',)
        }),
        ('Informations système', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',)
        }),
    )
    
    def afficher_client(self, obj):
        """Affiche le nom du client"""
        return obj.client.nom_complet
    afficher_client.short_description = 'Client'
    
    def afficher_chambre(self, obj):
        """Affiche le numéro de chambre"""
        return f"Chambre {obj.chambre.numero}"
    afficher_chambre.short_description = 'Chambre'
    
    def afficher_prix_total(self, obj):
        """Affiche le prix total formaté"""
        return format_html(
            '<strong>{} FCFA</strong>',
            f'{obj.prix_total:,.0f}'
        )
    afficher_prix_total.short_description = 'Prix total'
    
    def afficher_montant_verse(self, obj):
        """Affiche le montant versé formaté"""
        return format_html(
            '<span style="color: #28a745;">{} FCFA</span>',
            f'{obj.montant_verse:,.0f}'
        )
    afficher_montant_verse.short_description = 'Versé'
    
    def afficher_montant_restant(self, obj):
        """Affiche le montant restant formaté"""
        color = '#dc3545' if obj.montant_restant > 0 else '#28a745'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{} FCFA</span>',
            color,
            f'{obj.montant_restant:,.0f}'
        )
    afficher_montant_restant.short_description = 'Restant'
    
    def afficher_statut_paiement(self, obj):
        """Affiche le statut de paiement avec couleur"""
        colors = {
            'non_paye': '#dc3545',
            'avance': '#ffc107',
            'solde': '#28a745'
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px; font-weight: bold;">{}</span>',
            colors.get(obj.statut_paiement, '#6c757d'),
            obj.get_statut_paiement_display()
        )
    afficher_statut_paiement.short_description = 'Paiement'
    
    def afficher_statut_reservation(self, obj):
        """Affiche le statut de réservation avec couleur"""
        colors = {
            'en_cours': '#007bff',
            'terminee': '#28a745',
            'annulee': '#6c757d'
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            colors.get(obj.statut_reservation, '#6c757d'),
            obj.get_statut_reservation_display()
        )
    afficher_statut_reservation.short_description = 'Statut'
    
    actions = ['marquer_solde', 'effectuer_checkout', 'annuler_reservation']
    
    def marquer_solde(self, request, queryset):
        """Action pour marquer comme soldé"""
        for reservation in queryset:
            reservation.montant_verse = reservation.prix_total
            reservation.save()
        self.message_user(request, f'{queryset.count()} réservation(s) marquée(s) comme soldée(s)')
    marquer_solde.short_description = "Marquer comme Soldé"
    
    def effectuer_checkout(self, request, queryset):
        """Action pour effectuer le check-out"""
        for reservation in queryset:
            reservation.checkout()
        self.message_user(request, f'Check-out effectué pour {queryset.count()} réservation(s)')
    effectuer_checkout.short_description = "Effectuer Check-out"
    
    def annuler_reservation(self, request, queryset):
        """Action pour annuler des réservations"""
        for reservation in queryset:
            reservation.annuler()
        self.message_user(request, f'{queryset.count()} réservation(s) annulée(s)')
    annuler_reservation.short_description = "Annuler réservation"


@admin.register(MouvementCaisse)
class MouvementCaisseAdmin(admin.ModelAdmin):
    """Configuration de l'admin pour la caisse"""
    
    list_display = [
        'id',
        'date_mouvement',
        'afficher_type',
        'categorie',
        'afficher_montant',
        'description_courte',
        'afficher_reservation'
    ]
    
    list_filter = [
        'type_mouvement',
        'categorie',
        'date_mouvement'
    ]
    
    search_fields = [
        'description',
        'reservation__client__nom_complet'
    ]
    
    readonly_fields = ['date_mouvement']
    
    autocomplete_fields = ['reservation']
    
    fieldsets = (
        ('Mouvement', {
            'fields': ('type_mouvement', 'categorie', 'montant')
        }),
        ('Détails', {
            'fields': ('description', 'reservation')
        }),
        ('Informations système', {
            'fields': ('date_mouvement',),
            'classes': ('collapse',)
        }),
    )
    
    def afficher_type(self, obj):
        """Affiche le type avec icône et couleur"""
        if obj.type_mouvement == 'entree':
            return format_html(
                '<span style="color: #28a745; font-weight: bold;">⬇️ {}</span>',
                obj.get_type_mouvement_display()
            )
        else:
            return format_html(
                '<span style="color: #dc3545; font-weight: bold;">⬆️ {}</span>',
                obj.get_type_mouvement_display()
            )
    afficher_type.short_description = 'Type'
    
    def afficher_montant(self, obj):
        """Affiche le montant avec couleur selon le type"""
        color = '#28a745' if obj.type_mouvement == 'entree' else '#dc3545'
        prefix = '+' if obj.type_mouvement == 'entree' else '-'
        return format_html(
            '<span style="color: {}; font-weight: bold; font-size: 14px;">{}{} FCFA</span>',
            color,
            prefix,
            f'{obj.montant:,.0f}'
        )
    afficher_montant.short_description = 'Montant'
    
    def description_courte(self, obj):
        """Affiche une description tronquée"""
        if len(obj.description) > 50:
            return obj.description[:50] + '...'
        return obj.description
    description_courte.short_description = 'Description'
    
    def afficher_reservation(self, obj):
        """Affiche la réservation liée si elle existe"""
        if obj.reservation:
            return format_html(
                '<a href="/admin/gestion_residence/reservation/{}/change/">Réservation #{}</a>',
                obj.reservation.id,
                obj.reservation.id
            )
        return '-'
    afficher_reservation.short_description = 'Réservation liée'
    
    def changelist_view(self, request, extra_context=None):
        """Ajoute des statistiques dans la vue liste"""
        extra_context = extra_context or {}
        
        # Calculer le solde actuel
        extra_context['solde_actuel'] = MouvementCaisse.solde_actuel()
        
        # Statistiques du mois en cours
        from datetime import datetime
        now = datetime.now()
        stats = MouvementCaisse.statistiques_mois(now.month, now.year)
        extra_context['stats_mois'] = stats
        
        return super().changelist_view(request, extra_context)


# Configuration du site admin
admin.site.site_header = "Gestion de Résidence - Administration"
admin.site.site_title = "Gestion Résidence"
admin.site.index_title = "Tableau de bord"