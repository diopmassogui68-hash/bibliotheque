# api/models.py
from django.db import models
from django.contrib.auth.models import User


class Auteur(models.Model):
    """
    Représente un auteur de livres.
    Django crée automatiquement un champ 'id' (clé primaire).
    """
    # CharField : texte de longueur limitée (obligatoire)
    nom = models.CharField(
        max_length=200,
        verbose_name='Nom complet'
    )
    # TextField : texte long (optionnel avec blank=True, null=True)
    biographie = models.TextField(
        blank=True,   # Formulaires : champ non obligatoire
        null=True,    # Base de données : colonne peut être NULL
        verbose_name='Biographie'
    )
    # CharField optionnel
    nationalite = models.CharField(
        max_length=100,
        blank=True,
        default='',
        verbose_name='Nationalité'
    )
    # DateField : date (auto_now_add = rempli automatiquement à la création)
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Date de création'
    )

    def __str__(self):
        # Représentation lisible dans l'admin et le shell
        return self.nom

    class Meta:
        # Ordre par défaut des requêtes
        ordering = ['nom']
        verbose_name = 'Auteur'
        verbose_name_plural = 'Auteurs'


class Tag(models.Model):
    nom = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.nom

    class Meta:
        verbose_name = 'Tag'
        verbose_name_plural = 'Tags'


class Livre(models.Model):
    """
    Représente un livre. Chaque livre a UN auteur (ForeignKey = N vers 1).
    Un auteur peut avoir PLUSIEURS livres.
    """
    # Choix prédéfinis pour le champ categorie
    CATEGORIES = [
        ('roman', 'Roman'),
        ('essai', 'Essai'),
        ('poesie', 'Poésie'),
        ('bd', 'Bande dessinée'),
        ('science', 'Science'),
        ('histoire', 'Histoire'),
    ]

    titre = models.CharField(max_length=300, verbose_name='Titre')
    # CharField avec unique=True : valeur unique dans toute la table
    isbn = models.CharField(
        max_length=17,
        unique=True,
        verbose_name='ISBN'
    )
    # IntegerField avec validation de plage
    annee_publication = models.IntegerField(
        verbose_name='Année de publication'
    )
    # Choix avec valeur par défaut
    categorie = models.CharField(
        max_length=20,
        choices=CATEGORIES,
        default='roman',
        verbose_name='Catégorie'
    )
    # ForeignKey : relation N livres → 1 auteur
    # on_delete=CASCADE : si l'auteur est supprimé, ses livres aussi
    auteur = models.ForeignKey(
        Auteur,
        on_delete=models.CASCADE,
        related_name='livres',  # auteur.livres.all() retourne ses livres
        verbose_name='Auteur'
    )
    disponible = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    # ManyToMany : un livre peut avoir plusieurs tags, un tag plusieurs livres
    # blank=True : optionnel (pas de tags obligatoires)
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name='livres'  # tag.livres.all() retourne les livres du tag
    )

    # Champ créateur (pour les permissions EstProprietaireOuReadOnly)
    cree_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='livres_crees',
        verbose_name='Créé par'
    )

    def __str__(self):
        return f'{self.titre} ({self.annee_publication})'

    class Meta:
        ordering = ['-annee_publication', 'titre']
        verbose_name = 'Livre'
        verbose_name_plural = 'Livres'


class Emprunt(models.Model):
    """
    Représente un emprunt de livre par un utilisateur.
    """
    utilisateur = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='emprunts',
        verbose_name='Utilisateur'
    )
    livre = models.ForeignKey(
        Livre,
        on_delete=models.CASCADE,
        related_name='emprunts',
        verbose_name='Livre'
    )
    date_emprunt = models.DateField(
        auto_now_add=True,
        verbose_name='Date d\'emprunt'
    )
    date_retour_prevue = models.DateField(
        verbose_name='Date de retour prévue'
    )
    rendu = models.BooleanField(
        default=False,
        verbose_name='Rendu'
    )

    def __str__(self):
        return f'{self.utilisateur} - {self.livre} ({self.date_emprunt})'

    class Meta:
        ordering = ['-date_emprunt']
        verbose_name = 'Emprunt'
        verbose_name_plural = 'Emprunts'


class ProfilLecteur(models.Model):
    """
    Profil étendu pour chaque utilisateur (OneToOne).
    """
    utilisateur = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profil',
        verbose_name='Utilisateur'
    )
    adresse = models.CharField(
        max_length=300,
        blank=True,
        default='',
        verbose_name='Adresse'
    )
    telephone = models.CharField(
        max_length=20,
        blank=True,
        default='',
        verbose_name='Téléphone'
    )
    date_naissance = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date de naissance'
    )
    livres_favoris = models.ManyToManyField(
        Livre,
        blank=True,
        related_name='favoris_de',
        verbose_name='Livres favoris'
    )

    def __str__(self):
        return f'Profil de {self.utilisateur.username}'

    class Meta:
        verbose_name = 'Profil Lecteur'
        verbose_name_plural = 'Profils Lecteurs'
