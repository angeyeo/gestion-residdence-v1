from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q
from django.utils import timezone
from django.http import JsonResponse
from datetime import datetime
from .models import Client, Chambre, Reservation, MouvementCaisse
from .forms import ClientForm, ChambreForm, ReservationForm, PaiementForm, MouvementCaisseForm


# ==================== AUTHENTIFICATION ====================

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Bienvenue {user.username} !')
            return redirect('dashboard')
        else:
            messages.error(request, 'Nom d\'utilisateur ou mot de passe incorrect')
    
    return render(request, 'auth/login.html')


def logout_view(request):
    logout(request)
    messages.info(request, 'Vous avez été déconnecté avec succès')
    return redirect('login')


# ==================== DASHBOARD ====================

@login_required(login_url='login')
def dashboard(request):
    total_chambres = Chambre.objects.count()
    chambres_libres = Chambre.objects.filter(statut='libre').count()
    chambres_occupees = Chambre.objects.filter(statut='occupee').count()
    chambres_maintenance = Chambre.objects.filter(statut='maintenance').count()
    
    reservations_actives = Reservation.objects.filter(statut_reservation='en_cours').count()
    reservations_aujourdhui = Reservation.objects.filter(
        date_arrivee=timezone.now().date(),
        statut_reservation='en_cours'
    ).count()
    reservations_impayees = Reservation.objects.filter(
        statut_paiement='non_paye',
        statut_reservation='en_cours'
    ).count()
    
    now = timezone.now()
    debut_mois = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    encaissements_mois = MouvementCaisse.objects.filter(
        type_mouvement='entree',
        date_mouvement__gte=debut_mois
    ).aggregate(total=Sum('montant'))['total'] or 0
    
    solde_caisse = MouvementCaisse.solde_actuel()
    toutes_reservations = Reservation.objects.select_related('client', 'chambre').order_by('-date_creation')[:20]
    arrivees_aujourdhui = Reservation.objects.filter(
        date_arrivee=timezone.now().date(),
        statut_reservation='en_cours'
    ).select_related('client', 'chambre')
    departs_aujourdhui = Reservation.objects.filter(
        date_depart=timezone.now().date(),
        statut_reservation='en_cours'
    ).select_related('client', 'chambre')
    
    form = ReservationForm()
    
    context = {
        'total_chambres': total_chambres,
        'chambres_libres': chambres_libres,
        'chambres_occupees': chambres_occupees,
        'chambres_maintenance': chambres_maintenance,
        'reservations_actives': reservations_actives,
        'reservations_aujourdhui': reservations_aujourdhui,
        'reservations_impayees': reservations_impayees,
        'encaissements_mois': encaissements_mois,
        'solde_caisse': solde_caisse,
        'toutes_reservations': toutes_reservations,
        'arrivees_aujourdhui': arrivees_aujourdhui,
        'departs_aujourdhui': departs_aujourdhui,
        'form': form,
        'date_actuelle': timezone.now(),
    }
    
    return render(request, 'dashboard/index.html', context)


# ==================== CLIENTS ====================

@login_required(login_url='login')
def liste_clients(request):
    search = request.GET.get('search', '')
    
    clients = Client.objects.all()
    if search:
        clients = clients.filter(
            Q(nom_complet__icontains=search) |
            Q(numero_telephone__icontains=search) |
            Q(numero_cni__icontains=search)
        )
    
    clients = clients.order_by('-date_inscription')
    
    context = {
        'clients': clients,
        'search': search,
    }
    return render(request, 'clients/liste.html', context)


@login_required(login_url='login')
def nouveau_client(request):
    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            client = form.save()
            messages.success(request, f'Client {client.nom_complet} créé avec succès !')
            return redirect('liste_clients')
    else:
        form = ClientForm()
    
    context = {'form': form, 'action': 'Nouveau'}
    return render(request, 'clients/form.html', context)


@login_required(login_url='login')
def modifier_client(request, pk):
    client = get_object_or_404(Client, pk=pk)
    
    if request.method == 'POST':
        form = ClientForm(request.POST, instance=client)
        if form.is_valid():
            form.save()
            messages.success(request, f'Client {client.nom_complet} modifié avec succès !')
            return redirect('liste_clients')
    else:
        form = ClientForm(instance=client)
    
    context = {'form': form, 'action': 'Modifier', 'client': client}
    return render(request, 'clients/form.html', context)


@login_required(login_url='login')
def supprimer_client(request, pk):
    client = get_object_or_404(Client, pk=pk)
    
    if request.method == 'POST':
        nom = client.nom_complet
        client.delete()
        messages.success(request, f'Client {nom} supprimé avec succès !')
        return redirect('liste_clients')
    
    context = {'client': client}
    return render(request, 'clients/supprimer.html', context)


# ==================== CHAMBRES ====================

@login_required(login_url='login')
def liste_chambres(request):
    statut_filter = request.GET.get('statut', '')
    
    chambres = Chambre.objects.all()
    if statut_filter:
        chambres = chambres.filter(statut=statut_filter)
    
    chambres = chambres.order_by('numero')
    
    context = {
        'chambres': chambres,
        'statut_filter': statut_filter,
    }
    return render(request, 'chambres/liste.html', context)


@login_required(login_url='login')
def nouvelle_chambre(request):
    if request.method == 'POST':
        form = ChambreForm(request.POST)
        if form.is_valid():
            chambre = form.save()
            messages.success(request, f'Chambre {chambre.numero} créée avec succès !')
            return redirect('liste_chambres')
    else:
        form = ChambreForm()
    
    context = {'form': form, 'action': 'Nouvelle'}
    return render(request, 'chambres/form.html', context)


@login_required(login_url='login')
def modifier_chambre(request, pk):
    chambre = get_object_or_404(Chambre, pk=pk)
    
    if request.method == 'POST':
        form = ChambreForm(request.POST, instance=chambre)
        if form.is_valid():
            form.save()
            messages.success(request, f'Chambre {chambre.numero} modifiée avec succès !')
            return redirect('liste_chambres')
    else:
        form = ChambreForm(instance=chambre)
    
    context = {'form': form, 'action': 'Modifier', 'chambre': chambre}
    return render(request, 'chambres/form.html', context)


@login_required(login_url='login')
def supprimer_chambre(request, pk):
    chambre = get_object_or_404(Chambre, pk=pk)
    
    if request.method == 'POST':
        numero = chambre.numero
        chambre.delete()
        messages.success(request, f'Chambre {numero} supprimée avec succès !')
        return redirect('liste_chambres')
    
    context = {'chambre': chambre}
    return render(request, 'chambres/supprimer.html', context)


# ==================== RÉSERVATIONS ====================

@login_required(login_url='login')
def liste_reservations(request):
    reservations = Reservation.objects.select_related('client', 'chambre').order_by('-date_creation')
    
    context = {'reservations': reservations}
    return render(request, 'reservations/liste.html', context)


@login_required(login_url='login')
def nouvelle_reservation(request):
    """Vue pour créer une nouvelle réservation"""
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        
        # Vérifier si c'est une requête AJAX
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        
        if form.is_valid():
            try:
                reservation = form.save()
                messages.success(request, f'Réservation créée pour {reservation.client.nom_complet} !')
                
                if is_ajax:
                    return JsonResponse({
                        'success': True,
                        'message': 'Réservation créée avec succès !',
                        'reservation_id': reservation.id
                    })
                else:
                    return redirect('liste_reservations')
                    
            except Exception as e:
                if is_ajax:
                    return JsonResponse({
                        'success': False,
                        'message': f'Erreur : {str(e)}'
                    }, status=400)
                else:
                    messages.error(request, f'Erreur : {str(e)}')
        else:
            # Il y a des erreurs de validation
            if is_ajax:
                errors = {}
                for field, error_list in form.errors.items():
                    if field == '__all__':
                        errors['general'] = [str(e) for e in error_list]
                    else:
                        errors[field] = [str(e) for e in error_list]
                
                return JsonResponse({
                    'success': False,
                    'errors': errors,
                    'message': 'Veuillez corriger les erreurs dans le formulaire'
                }, status=400)
            else:
                # Afficher les erreurs dans les messages
                for field, errors_list in form.errors.items():
                    for error in errors_list:
                        messages.error(request, f'{field}: {error}')
    else:
        form = ReservationForm()
    
    context = {'form': form}
    return render(request, 'reservations/form.html', context)


@login_required(login_url='login')
def detail_reservation(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk)
    context = {'reservation': reservation}
    return render(request, 'reservations/detail.html', context)


@login_required(login_url='login')
def checkout_reservation(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk)
    reservation.checkout()
    messages.success(request, f'Check-out effectué pour {reservation.client.nom_complet}. Chambre {reservation.chambre.numero} libérée.')
    return redirect('liste_reservations')


@login_required(login_url='login')
def enregistrer_paiement(request, pk):
    """Vue pour enregistrer un paiement supplémentaire"""
    reservation = get_object_or_404(Reservation, pk=pk)
    
    if request.method == 'POST':
        montant = request.POST.get('montant')
        
        try:
            montant = float(montant)
            
            if montant <= 0:
                messages.error(request, 'Le montant doit être supérieur à 0')
            elif montant > float(reservation.montant_restant):
                messages.error(request, f'Le montant ne peut pas dépasser le montant restant ({reservation.montant_restant:,.0f} FCFA)')
            else:
                # Enregistrer le paiement
                reservation.enregistrer_paiement(montant)
                messages.success(request, f'Paiement de {montant:,.0f} FCFA enregistré avec succès !')
                
        except ValueError:
            messages.error(request, 'Montant invalide')
        except Exception as e:
            messages.error(request, f'Erreur : {str(e)}')
    
    # Rediriger vers la page précédente ou le dashboard
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


# ==================== CAISSE ====================

@login_required(login_url='login')
def caisse(request):
    mouvements = MouvementCaisse.objects.all().order_by('-date_mouvement')[:50]
    
    now = timezone.now()
    stats = MouvementCaisse.statistiques_mois(now.month, now.year)
    solde = MouvementCaisse.solde_actuel()
    
    context = {
        'mouvements': mouvements,
        'stats': stats,
        'solde': solde,
    }
    return render(request, 'caisse/index.html', context)


@login_required(login_url='login')
def nouveau_mouvement(request):
    if request.method == 'POST':
        form = MouvementCaisseForm(request.POST)
        if form.is_valid():
            mouvement = form.save()
            type_text = 'Entrée' if mouvement.type_mouvement == 'entree' else 'Sortie'
            messages.success(request, f'{type_text} de {mouvement.montant:,.0f} FCFA enregistrée !')
            return redirect('caisse')
    else:
        form = MouvementCaisseForm()
    
    context = {'form': form}
    return render(request, 'caisse/form.html', context)


# ==================== AJAX ====================

@login_required(login_url='login')
def calculer_prix(request):
    if request.method == 'GET':
        chambre_id = request.GET.get('chambre_id')
        date_arrivee = request.GET.get('date_arrivee')
        date_depart = request.GET.get('date_depart')
        
        if not all([chambre_id, date_arrivee, date_depart]):
            return JsonResponse({'success': False, 'message': 'Paramètres manquants'}, status=400)
        
        try:
            chambre = Chambre.objects.get(id=chambre_id)
            arrivee = datetime.strptime(date_arrivee, '%Y-%m-%d').date()
            depart = datetime.strptime(date_depart, '%Y-%m-%d').date()
            
            if depart <= arrivee:
                return JsonResponse({'success': False, 'message': 'Date invalide'}, status=400)
            
            nombre_jours = (depart - arrivee).days
            prix_total = chambre.prix_journalier * nombre_jours
            
            return JsonResponse({
                'success': True,
                'nombre_jours': nombre_jours,
                'prix_journalier': float(chambre.prix_journalier),
                'prix_total': float(prix_total)
            })
        except:
            return JsonResponse({'success': False}, status=404)
    
    return JsonResponse({'success': False}, status=405)