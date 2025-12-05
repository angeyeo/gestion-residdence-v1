from django import forms
from .models import Reservation, Client, Chambre, MouvementCaisse
from django.core.exceptions import ValidationError


class ClientForm(forms.ModelForm):
    """Formulaire pour créer/modifier un client"""
    
    class Meta:
        model = Client
        fields = ['nom_complet', 'numero_telephone', 'numero_cni']
        widgets = {
            'nom_complet': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Kouassi Ali'}),
            'numero_telephone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+225 07 12 34 56 78'}),
            'numero_cni': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: CI1234567890'}),
        }
        labels = {
            'nom_complet': 'Nom complet *',
            'numero_telephone': 'Numéro de téléphone *',
            'numero_cni': 'Numéro CNI *',
        }


class ChambreForm(forms.ModelForm):
    """Formulaire pour créer/modifier une chambre"""
    
    class Meta:
        model = Chambre
        fields = ['numero', 'type_chambre', 'prix_journalier', 'description', 'statut']
        widgets = {
            'numero': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: 101'}),
            'type_chambre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Simple, Double, Suite'}),
            'prix_journalier': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '15000', 'min': '0'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Description optionnelle'}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'numero': 'Numéro de chambre *',
            'type_chambre': 'Type de chambre *',
            'prix_journalier': 'Prix journalier (FCFA) *',
            'description': 'Description',
            'statut': 'Statut',
        }


class ReservationForm(forms.ModelForm):
    """Formulaire pour créer/modifier une réservation"""
    
    class Meta:
        model = Reservation
        fields = ['client', 'chambre', 'date_arrivee', 'date_depart', 'montant_verse']
        widgets = {
            'client': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'chambre': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'date_arrivee': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
            'date_depart': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
            'montant_verse': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0', 'min': '0', 'step': '1'}),
        }
        labels = {
            'client': 'Client *',
            'chambre': 'Chambre *',
            'date_arrivee': 'Date d\'arrivée *',
            'date_depart': 'Date de départ *',
            'montant_verse': 'Montant versé (optionnel)',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Afficher seulement les chambres libres pour nouvelle réservation
        if not self.instance.pk:
            self.fields['chambre'].queryset = Chambre.objects.filter(statut='libre')
        
        if not self.fields['chambre'].queryset.exists():
            self.fields['chambre'].empty_label = "Aucune chambre disponible"
        else:
            self.fields['chambre'].empty_label = "Sélectionnez une chambre"
        
        self.fields['client'].empty_label = "Sélectionnez un client"
    
    def clean(self):
        cleaned_data = super().clean()
        date_arrivee = cleaned_data.get('date_arrivee')
        date_depart = cleaned_data.get('date_depart')
        chambre = cleaned_data.get('chambre')
        montant_verse = cleaned_data.get('montant_verse')
        
        if date_arrivee and date_depart:
            if date_depart <= date_arrivee:
                raise ValidationError("La date de départ doit être après la date d'arrivée")
        
        if chambre and not self.instance.pk and not chambre.est_disponible():
            raise ValidationError(f"La chambre {chambre.numero} n'est pas disponible")
        
        if montant_verse and chambre and date_arrivee and date_depart:
            nombre_jours = (date_depart - date_arrivee).days
            prix_total = chambre.prix_journalier * nombre_jours
            
            if montant_verse > prix_total:
                raise ValidationError(f"Le montant versé ne peut pas dépasser le prix total ({prix_total:,.0f} FCFA)")
        
        return cleaned_data


class PaiementForm(forms.Form):
    """Formulaire pour enregistrer un paiement supplémentaire"""
    
    montant = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0.01,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Montant', 'min': '1'}),
        label='Montant à verser (FCFA) *'
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Description optionnelle'}),
        label='Description'
    )


class MouvementCaisseForm(forms.ModelForm):
    """Formulaire pour ajouter un mouvement de caisse"""
    
    class Meta:
        model = MouvementCaisse
        fields = ['type_mouvement', 'categorie', 'montant', 'description']
        widgets = {
            'type_mouvement': forms.Select(attrs={'class': 'form-select'}),
            'categorie': forms.Select(attrs={'class': 'form-select'}),
            'montant': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '10000', 'min': '1'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Description du mouvement'}),
        }
        labels = {
            'type_mouvement': 'Type de mouvement *',
            'categorie': 'Catégorie *',
            'montant': 'Montant (FCFA) *',
            'description': 'Description *',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filtrer les catégories selon le type
        if 'type_mouvement' in self.data:
            type_mv = self.data.get('type_mouvement')
            if type_mv == 'entree':
                self.fields['categorie'].choices = [
                    ('autre_entree', 'Autre entrée'),
                ]
            elif type_mv == 'sortie':
                self.fields['categorie'].choices = [
                    ('salaire', 'Salaire'),
                    ('fourniture', 'Fournitures'),
                    ('maintenance', 'Maintenance'),
                    ('electricite', 'Électricité'),
                    ('eau', 'Eau'),
                    ('autre_sortie', 'Autre sortie'),
                ]