from django.db import models
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from decimal import Decimal


class Client(models.Model):
    """Modèle pour gérer les clients de la résidence"""
    
    # Validateur pour le numéro de téléphone ivoirien
    phone_regex = RegexValidator(
        regex=r'^\+?225?\d{10}$',
        message="Le numéro doit être au format: '+22501234567' ou '0712345678'"
    )
    
    nom_complet = models.CharField(max_length=100, verbose_name="Nom complet")
    numero_telephone = models.CharField(
        validators=[phone_regex],
        max_length=20,
        verbose_name="Numéro de téléphone"
    )
    numero_cni = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Numéro CNI"
    )
    date_inscription = models.DateTimeField(auto_now_add=True, verbose_name="Date d'inscription")
    
    class Meta:
        verbose_name = "Client"
        verbose_name_plural = "Clients"
        ordering = ['-date_inscription']
    
    def __str__(self):
        return f"{self.nom_complet} - {self.numero_telephone}"
    
    def nombre_reservations(self):
        """Retourne le nombre total de réservations du client"""
        return self.reservation_set.count()
    
    def reservations_actives(self):
        """Retourne les réservations en cours du client"""
        return self.reservation_set.filter(statut_reservation='en_cours')


class Chambre(models.Model):
    """Modèle pour gérer les chambres de la résidence"""
    
    STATUT_CHOICES = [
        ('libre', 'Libre'),
        ('occupee', 'Occupée'),
        ('maintenance', 'En maintenance'),
    ]
    
    numero = models.CharField(
        max_length=10,
        unique=True,
        verbose_name="Numéro de chambre"
    )
    type_chambre = models.CharField(
        max_length=50,
        verbose_name="Type de chambre",
        help_text="Ex:residence meuble"
    )
    prix_journalier = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Prix journalier (FCFA)"
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name="Description"
    )
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='libre',
        verbose_name="Statut"
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Chambre"
        verbose_name_plural = "Chambres"
        ordering = ['numero']
    
    def __str__(self):
        return f"Chambre {self.numero} - {self.type_chambre}"
    
    def est_disponible(self):
        """Vérifie si la chambre est disponible"""
        return self.statut == 'libre'
    
    def reservation_active(self):
        """Retourne la réservation active s'il y en a une"""
        return self.reservation_set.filter(statut_reservation='en_cours').first()


class Reservation(models.Model):
    """Modèle pour gérer les réservations"""
    
    STATUT_PAIEMENT_CHOICES = [
        ('non_paye', 'Non payé'),
        ('avance', 'Avance versée'),
        ('solde', 'Soldé'),
    ]
    
    STATUT_RESERVATION_CHOICES = [
        ('en_cours', 'En cours'),
        ('terminee', 'Terminée'),
        ('annulee', 'Annulée'),
    ]
    
    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        verbose_name="Client"
    )
    chambre = models.ForeignKey(
        Chambre,
        on_delete=models.CASCADE,
        verbose_name="Chambre"
    )
    date_arrivee = models.DateField(verbose_name="Date d'arrivée")
    date_depart = models.DateField(verbose_name="Date de départ")
    nombre_jours = models.IntegerField(editable=False, verbose_name="Nombre de jours")
    prix_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        editable=False,
        verbose_name="Prix total (FCFA)"
    )
    montant_verse = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Montant versé (FCFA)"
    )
    montant_restant = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        editable=False,
        verbose_name="Montant restant (FCFA)"
    )
    statut_paiement = models.CharField(
        max_length=20,
        choices=STATUT_PAIEMENT_CHOICES,
        default='non_paye',
        verbose_name="Statut de paiement"
    )
    statut_reservation = models.CharField(
        max_length=20,
        choices=STATUT_RESERVATION_CHOICES,
        default='en_cours',
        verbose_name="Statut de la réservation"
    )
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"
        ordering = ['-date_creation']
    
    def __str__(self):
        return f"{self.client.nom_complet} - Chambre {self.chambre.numero} ({self.date_arrivee})"
    
    def clean(self):
        """Validation personnalisée"""
        # Vérifier que les dates sont présentes
        if not self.date_arrivee or not self.date_depart:
            return
        
        # Vérifier que la date de départ est après la date d'arrivée
        if self.date_depart <= self.date_arrivee:
            raise ValidationError("La date de départ doit être après la date d'arrivée")
        
        # Vérifier que la chambre est disponible (sauf si on modifie)
        if not self.pk and self.chambre:  # Nouvelle réservation
            if not self.chambre.est_disponible():
                raise ValidationError(f"La chambre {self.chambre.numero} n'est pas disponible")
        
        # Calculer le prix total temporairement pour la validation
        if self.chambre and self.date_arrivee and self.date_depart:
            nombre_jours = (self.date_depart - self.date_arrivee).days
            prix_temp = self.chambre.prix_journalier * nombre_jours
            
            # Vérifier que le montant versé ne dépasse pas le prix total
            if self.montant_verse and self.montant_verse > prix_temp:
                raise ValidationError("Le montant versé ne peut pas dépasser le prix total")
    
    def save(self, *args, **kwargs):
    # Récupérer skip_caisse si présent
        skip_caisse = kwargs.pop('skip_caisse', False)

        # Vérifier que les dates sont présentes
        if not self.date_arrivee or not self.date_depart:
            raise ValidationError("Les dates d'arrivée et de départ sont obligatoires")
        
        # Calcul du nombre de jours
        self.nombre_jours = (self.date_depart - self.date_arrivee).days
        
        # Calcul du prix total
        self.prix_total = self.chambre.prix_journalier * self.nombre_jours
        
        # S'assurer que montant_verse n'est pas None
        if self.montant_verse is None:
            self.montant_verse = Decimal('0')
        
        # Calcul du montant restant
        self.montant_restant = self.prix_total - self.montant_verse
        
        # Mise à jour du statut de paiement
        if self.montant_verse == 0:
            self.statut_paiement = 'non_paye'
        elif self.montant_verse >= self.prix_total:
            self.statut_paiement = 'solde'
        else:
            self.statut_paiement = 'avance'
        
        # Mise à jour du statut de la chambre
        if self.statut_reservation == 'en_cours':
            self.chambre.statut = 'occupee'
            self.chambre.save()
        
        super().save(*args, **kwargs)
        
        # Créer une entrée en caisse si un montant est versé lors de la création
        if not skip_caisse and self.montant_verse > 0:
            entree_existe = MouvementCaisse.objects.filter(
                reservation=self,
                montant=self.montant_verse
            ).exists()
            
            if not entree_existe:
                MouvementCaisse.objects.create(
                    type_mouvement='entree',
                    categorie='reservation',
                    montant=self.montant_verse,
                    description=f"Paiement initial - {self.client.nom_complet} - Chambre {self.chambre.numero}",
                    reservation=self
                )

    
    def enregistrer_paiement(self, montant, description=""):
        """Méthode pour enregistrer un paiement supplémentaire"""
        if montant <= 0:
            raise ValueError("Le montant doit être supérieur à 0")
        
        if montant > self.montant_restant:
            raise ValueError(f"Le montant dépasse le montant restant ({self.montant_restant} FCFA)")
        
        # Mettre à jour le montant versé
        self.montant_verse += Decimal(str(montant))
        self.save(skip_caisse=True)  # Skip pour éviter double création
        
        # Créer l'entrée en caisse
        desc = description or f"Paiement complémentaire - {self.client.nom_complet} - Chambre {self.chambre.numero}"
        MouvementCaisse.objects.create(
            type_mouvement='entree',
            categorie='reservation',
            montant=montant,
            description=desc,
            reservation=self
        )
    
    def checkout(self):
        """Effectue le check-out : termine la réservation et libère la chambre"""
        self.statut_reservation = 'terminee'
        self.chambre.statut = 'libre'
        self.chambre.save()
        self.save()
    
    def annuler(self):
        """Annule la réservation et libère la chambre"""
        self.statut_reservation = 'annulee'
        if self.chambre.statut == 'occupee':
            self.chambre.statut = 'libre'
            self.chambre.save()
        self.save()


class MouvementCaisse(models.Model):
    """Modèle pour gérer les mouvements de caisse (entrées et sorties)"""
    
    TYPE_CHOICES = [
        ('entree', 'Entrée'),
        ('sortie', 'Sortie'),
    ]
    
    CATEGORIE_CHOICES = [
        ('reservation', 'Paiement réservation'),
        ('autre_entree', 'Autre entrée'),
        ('salaire', 'Salaire'),
        ('fourniture', 'Fournitures'),
        ('maintenance', 'Maintenance'),
        ('electricite', 'Électricité'),
        ('eau', 'Eau'),
        ('autre_sortie', 'Autre sortie'),
    ]
    
    type_mouvement = models.CharField(
        max_length=10,
        choices=TYPE_CHOICES,
        verbose_name="Type de mouvement"
    )
    categorie = models.CharField(
        max_length=20,
        choices=CATEGORIE_CHOICES,
        verbose_name="Catégorie"
    )
    montant = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Montant (FCFA)"
    )
    description = models.TextField(verbose_name="Description")
    reservation = models.ForeignKey(
        Reservation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Réservation liée"
    )
    date_mouvement = models.DateTimeField(auto_now_add=True, verbose_name="Date du mouvement")
    
    class Meta:
        verbose_name = "Mouvement de caisse"
        verbose_name_plural = "Mouvements de caisse"
        ordering = ['-date_mouvement']
    
    def __str__(self):
        return f"{self.get_type_mouvement_display()} - {self.montant} FCFA - {self.date_mouvement.strftime('%d/%m/%Y')}"
    
    def clean(self):
        """Validation personnalisée"""
        if self.montant <= 0:
            raise ValidationError("Le montant doit être supérieur à 0")
        
        # Vérifier la cohérence entre type et catégorie
        if self.type_mouvement == 'entree' and self.categorie in ['salaire', 'fourniture', 'maintenance', 'electricite', 'eau', 'autre_sortie']:
            raise ValidationError("Cette catégorie n'est pas valide pour une entrée")
        
        if self.type_mouvement == 'sortie' and self.categorie in ['reservation', 'autre_entree']:
            raise ValidationError("Cette catégorie n'est pas valide pour une sortie")
    
    @staticmethod
    def solde_actuel():
        """Calcule le solde actuel de la caisse"""
        entrees = MouvementCaisse.objects.filter(type_mouvement='entree').aggregate(
            total=models.Sum('montant')
        )['total'] or 0
        
        sorties = MouvementCaisse.objects.filter(type_mouvement='sortie').aggregate(
            total=models.Sum('montant')
        )['total'] or 0
        
        return entrees - sorties
    
    @staticmethod
    def statistiques_mois(mois, annee):
        """Retourne les statistiques d'un mois donné"""
        mouvements = MouvementCaisse.objects.filter(
            date_mouvement__month=mois,
            date_mouvement__year=annee
        )
        
        entrees = mouvements.filter(type_mouvement='entree').aggregate(
            total=models.Sum('montant')
        )['total'] or 0
        
        sorties = mouvements.filter(type_mouvement='sortie').aggregate(
            total=models.Sum('montant')
        )['total'] or 0
        
        return {
            'entrees': entrees,
            'sorties': sorties,
            'solde': entrees - sorties
        }