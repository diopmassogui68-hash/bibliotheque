# api/admin.py — Interface Superadmin Unfold Ultra Premium (100% Français)
from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Count
from django.utils import timezone
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display, action
from unfold.contrib.filters.admin import RangeDateFilter, ChoicesDropdownFilter, RelatedDropdownFilter
from .models import Auteur, Livre, Tag, Emprunt, ProfilLecteur


# ─── Inline livres dans Auteur ───────────────────────────────────────────────
class LivreInline(TabularInline):
    model            = Livre
    fields           = ['titre', 'categorie', 'annee_publication', 'disponible']
    extra            = 0
    show_change_link = True
    tab              = True


# ─── Auteur ──────────────────────────────────────────────────────────────────
@admin.register(Auteur)
class AuteurAdmin(ModelAdmin):
    list_display       = ['nom', 'nationalite', 'nombre_livres', 'date_creation']
    list_display_links = ['nom']
    search_fields      = ['nom', 'nationalite']
    list_per_page      = 20
    inlines            = [LivreInline]
    date_hierarchy     = 'date_creation'

    fieldsets = [
        ('Informations personnelles', {
            'fields':      ['nom', 'nationalite'],
            'description': 'Informations de base sur l\'auteur.',
        }),
        ('Biographie', {
            'fields':      ['biographie'],
            'description': 'Résumé de la vie et de l\'œuvre de l\'auteur.',
            'classes':     ['collapse'],
        }),
    ]

    @display(description='Nb livres', label=True, ordering='nb')
    def nombre_livres(self, obj):
        count = obj.livres.count()
        return str(count)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(nb=Count('livres'))


# ─── Livre ───────────────────────────────────────────────────────────────────
@admin.register(Livre)
class LivreAdmin(ModelAdmin):
    list_display       = ['titre', 'auteur', 'annee_publication', 'categorie_badge', 'badge_disponible', 'tags_liste']
    list_display_links = ['titre']
    list_filter        = [
        'disponible',
        ('categorie', ChoicesDropdownFilter),
        ('auteur',    RelatedDropdownFilter),
    ]
    search_fields      = ['titre', 'isbn', 'auteur__nom']
    list_per_page      = 25
    filter_horizontal  = ['tags']
    readonly_fields    = ['date_creation']
    save_on_top        = True

    fieldsets = [
        ('📖 Informations principales', {
            'fields':      ['titre', 'isbn', 'auteur', 'annee_publication', 'categorie'],
            'description': 'Renseignez les informations essentielles du livre.',
        }),
        ('🏷️ État & Classification', {
            'fields':      ['disponible', 'tags', 'cree_par'],
            'description': 'Définissez la disponibilité et les mots-clés du livre.',
        }),
        ('🕐 Métadonnées', {
            'fields':  ['date_creation'],
            'classes': ['collapse'],
        }),
    ]

    @display(description='Disponibilité', label={
        'Disponible':    'success',
        'Indisponible':  'danger',
    })
    def badge_disponible(self, obj):
        return 'Disponible' if obj.disponible else 'Indisponible'

    @display(description='Catégorie', label={
        'Roman':          'info',
        'Essai':          'warning',
        'Poésie':         'success',
        'Bande dessinée': 'danger',
        'Science':        'primary',
        'Histoire':       'warning',
    })
    def categorie_badge(self, obj):
        labels = {
            'roman':   'Roman',
            'essai':   'Essai',
            'poesie':  'Poésie',
            'bd':      'Bande dessinée',
            'science': 'Science',
            'histoire':'Histoire',
        }
        return labels.get(obj.categorie, obj.categorie)

    @display(description='Tags')
    def tags_liste(self, obj):
        tags = obj.tags.all()
        if not tags:
            return format_html('<span style="opacity:0.4">—</span>')
        badges = ' '.join(
            f'<span style="background:rgba(168,85,247,0.15);color:#a855f7;padding:1px 8px;border-radius:99px;font-size:11px">{t.nom}</span>'
            for t in tags
        )
        return format_html(badges)

    @action(description='✅ Marquer comme disponibles')
    def marquer_disponible(self, request, queryset):
        updated = queryset.update(disponible=True)
        self.message_user(request, f'{updated} livre(s) marqué(s) comme disponible(s).')

    @action(description='❌ Marquer comme indisponibles')
    def marquer_indisponible(self, request, queryset):
        updated = queryset.update(disponible=False)
        self.message_user(request, f'{updated} livre(s) marqué(s) comme indisponible(s).')

    actions = ['marquer_disponible', 'marquer_indisponible']


# ─── Tag ─────────────────────────────────────────────────────────────────────
@admin.register(Tag)
class TagAdmin(ModelAdmin):
    list_display       = ['nom_badge', 'nombre_livres']
    list_display_links = ['nom_badge']
    search_fields      = ['nom']

    @display(description='Tag')
    def nom_badge(self, obj):
        return format_html(
            '<span style="background:rgba(168,85,247,0.15);color:#a855f7;padding:2px 12px;border-radius:99px;font-weight:600">{}</span>',
            obj.nom
        )

    @display(description='Livres associés', label=True)
    def nombre_livres(self, obj):
        return str(obj.livres.count())


# ─── Emprunt ─────────────────────────────────────────────────────────────────
@admin.register(Emprunt)
class EmpruntAdmin(ModelAdmin):
    list_display       = ['utilisateur', 'livre_lien', 'date_emprunt', 'date_retour_prevue', 'retard_info', 'statut_rendu']
    list_display_links = ['utilisateur']
    list_filter        = [
        'rendu',
        ('date_emprunt', RangeDateFilter),
    ]
    search_fields      = ['utilisateur__username', 'livre__titre']
    date_hierarchy     = 'date_emprunt'
    list_per_page      = 20
    readonly_fields    = ['date_emprunt']
    save_on_top        = True

    fieldsets = [
        ('📋 Détails de l\'emprunt', {
            'fields':      ['utilisateur', 'livre', 'date_retour_prevue'],
            'description': 'Informations sur l\'emprunt en cours.',
        }),
        ('✅ Statut', {
            'fields':      ['rendu'],
            'description': 'Cochez si le livre a été rendu.',
        }),
        ('🕐 Dates', {
            'fields':  ['date_emprunt'],
            'classes': ['collapse'],
        }),
    ]

    @display(description='Livre')
    def livre_lien(self, obj):
        return format_html('<b>{}</b>', obj.livre.titre)

    @display(description='Retard', label={
        'En retard':     'danger',
        'Dans les temps':'success',
        'Rendu':         'info',
    })
    def retard_info(self, obj):
        if obj.rendu:
            return 'Rendu'
        today = timezone.now().date()
        if today > obj.date_retour_prevue:
            return 'En retard'
        return 'Dans les temps'

    @display(description='Statut', label={
        'Rendu':      'success',
        'En cours':   'warning',
    })
    def statut_rendu(self, obj):
        return 'Rendu' if obj.rendu else 'En cours'

    @action(description='✅ Marquer comme rendus')
    def marquer_rendu(self, request, queryset):
        updated = queryset.update(rendu=True)
        self.message_user(request, f'{updated} emprunt(s) marqué(s) comme rendu(s).')

    actions = ['marquer_rendu']


# ─── ProfilLecteur ───────────────────────────────────────────────────────────
@admin.register(ProfilLecteur)
class ProfilLecteurAdmin(ModelAdmin):
    list_display       = ['utilisateur', 'telephone', 'adresse_courte', 'nb_favoris', 'age']
    list_display_links = ['utilisateur']
    search_fields      = ['utilisateur__username', 'telephone']
    filter_horizontal  = ['livres_favoris']
    readonly_fields    = ['utilisateur']

    fieldsets = [
        ('👤 Informations personnelles', {
            'fields':      ['utilisateur', 'telephone', 'adresse', 'date_naissance'],
            'description': 'Coordonnées du lecteur.',
        }),
        ('❤️ Livres favoris', {
            'fields':      ['livres_favoris'],
            'description': 'Les livres préférés de ce lecteur.',
        }),
    ]

    @display(description='Adresse')
    def adresse_courte(self, obj):
        if not obj.adresse:
            return format_html('<span style="opacity:0.4">—</span>')
        return obj.adresse[:30] + ('…' if len(obj.adresse) > 30 else '')

    @display(description='Livres favoris', label=True)
    def nb_favoris(self, obj):
        return str(obj.livres_favoris.count())

    @display(description='Âge')
    def age(self, obj):
        if not obj.date_naissance:
            return format_html('<span style="opacity:0.4">—</span>')
        today = timezone.now().date()
        age = today.year - obj.date_naissance.year
        return f'{age} ans'