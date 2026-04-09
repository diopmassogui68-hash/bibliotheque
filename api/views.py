# api/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, generics, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from .models import Auteur, Livre, Tag, Emprunt, ProfilLecteur
from .serializers import (
    AuteurSerializer, LivreSerializer, LivreDetailSerializer,
    TagSerializer, EmpruntSerializer, ProfilLecteurSerializer
)
from .permissions import EstProprietaireOuReadOnly
from .filters import LivreFilter, EmpruntFilter
from .pagination import StandardPagination


# ─── APIView — Niveau 1 ─────────────────────────────────────────────────────

class AuteurListAPIView(APIView):
    """
    GET  /api/auteurs/ → liste tous les auteurs
    POST /api/auteurs/ → crée un nouvel auteur
    """

    def get(self, request):
        """Retourne la liste de tous les auteurs"""
        auteurs = Auteur.objects.all()
        serializer = AuteurSerializer(auteurs, many=True)  # many=True pour QuerySet
        return Response(serializer.data)  # 200 OK par défaut

    def post(self, request):
        """Crée un nouvel auteur depuis les données JSON du corps"""
        serializer = AuteurSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()  # appelle serializer.create()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AuteurDetailAPIView(APIView):
    """
    GET    /api/auteurs/{id}/ → détail d'un auteur
    PUT    /api/auteurs/{id}/ → mise à jour complète
    DELETE /api/auteurs/{id}/ → suppression
    """

    def get_object(self, pk):
        """Helper : récupère l'auteur ou lève une 404"""
        try:
            return Auteur.objects.get(pk=pk)
        except Auteur.DoesNotExist:
            from rest_framework.exceptions import NotFound
            raise NotFound('Auteur non trouvé')

    def get(self, request, pk):
        auteur = self.get_object(pk)
        serializer = AuteurSerializer(auteur)
        return Response(serializer.data)

    def put(self, request, pk):
        auteur = self.get_object(pk)
        # instance=auteur → mode mise à jour (appelle update())
        serializer = AuteurSerializer(auteur, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        auteur = self.get_object(pk)
        # partial=True → tous les champs deviennent optionnels
        serializer = AuteurSerializer(auteur, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        auteur = self.get_object(pk)
        auteur.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)  # 204 = succès sans contenu


# ─── Generic Views — Niveau 2 ───────────────────────────────────────────────

class LivreListCreateView(generics.ListCreateAPIView):
    queryset = Livre.objects.all().select_related('auteur')  # optimise les jointures SQL
    serializer_class = LivreSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        """
        Hook : exécuté juste avant save().
        Utile pour ajouter des données contextuelles (ex: créateur du livre)
        """
        serializer.save(cree_par=self.request.user)


class LivreDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Livre.objects.all()
    serializer_class = LivreSerializer

    def get_serializer_class(self):
        """Retourne un sérialiseur différent selon l'action"""
        if self.request.method == 'GET':
            return LivreDetailSerializer  # avec auteur imbriqué
        return LivreSerializer  # simple pour PUT/PATCH


# ─── ViewSets — Niveau 3 ────────────────────────────────────────────────────

class AuteurViewSet(viewsets.ModelViewSet):
    """
    ModelViewSet fournit TOUTES les actions CRUD :
    list, create, retrieve, update, partial_update, destroy
    """
    queryset = Auteur.objects.all()
    serializer_class = AuteurSerializer

    # Action personnalisée : URL /api/auteurs/{id}/livres/
    @action(detail=True, methods=['get'], url_path='livres')
    def livres(self, request, pk=None):
        """
        Action personnalisée : retourne les livres d'un auteur spécifique.
        detail=True → agit sur un objet précis (besoin de pk)
        """
        auteur = self.get_object()
        livres = auteur.livres.all()  # related_name='livres' défini sur ForeignKey
        serializer = LivreSerializer(livres, many=True)
        return Response(serializer.data)

    # Action non-détail : URL /api/auteurs/stats/
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Statistiques globales sur les auteurs"""
        data = {
            'total_auteurs': Auteur.objects.count(),
            'total_livres': Livre.objects.count(),
            'nationalites': list(Auteur.objects.values_list('nationalite', flat=True).distinct()),
        }
        return Response(data)

@method_decorator(cache_page(60 * 5), name='list')
class LivreViewSet(viewsets.ModelViewSet):
    """
    Version finale complète du ViewSet Livre avec :
    - Pagination, filtres, permissions, actions personnalisées
    """
    
    queryset = (
        Livre.objects
        .select_related('auteur')       # optimise ForeignKey
        .prefetch_related('tags')       # optimise ManyToMany
        .all()
    )
    permission_classes = [EstProprietaireOuReadOnly]
    pagination_class = StandardPagination
    filterset_class = LivreFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['titre', 'auteur__nom', 'isbn']
    ordering_fields = ['titre', 'annee_publication', 'date_creation']
    ordering = ['-date_creation']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return LivreDetailSerializer
        return LivreSerializer

    def get_permissions(self):
        if self.action == 'list':
            return [AllowAny()]
        if self.action in ['create', 'update', 'destroy']:
            return [IsAuthenticated()]
        return super().get_permissions()

    def perform_create(self, serializer):
        # Enregistre automatiquement l'utilisateur connecté comme créateur
        serializer.save(cree_par=self.request.user)

    @action(detail=False, methods=['get'])
    def disponibles(self, request):
        """Retourne uniquement les livres disponibles."""
        qs = self.get_queryset().filter(disponible=True)
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def emprunter(self, request, pk=None):
        """Change disponible=False sur le livre."""
        livre = self.get_object()
        if not livre.disponible:
            return Response(
                {'erreur': "Ce livre n'est pas disponible."},
                status=status.HTTP_400_BAD_REQUEST
            )
        livre.disponible = False
        livre.save()
        return Response({'message': f'Livre "{livre.titre}" emprunté avec succès.'})

    @action(detail=True, methods=['post'])
    def rendre(self, request, pk=None):
        """Change disponible=True sur le livre."""
        livre = self.get_object()
        livre.disponible = True
        livre.save()
        return Response({'message': f'Livre "{livre.titre}" rendu avec succès.'})
 
 

class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer


class EmpruntViewSet(viewsets.ModelViewSet):
    serializer_class = EmpruntSerializer
    filterset_class = EmpruntFilter
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Retourne uniquement les emprunts de l'utilisateur connecté (sauf admin)."""
        user = self.request.user
        if user.is_staff:
            return Emprunt.objects.all().select_related('utilisateur', 'livre')
        return Emprunt.objects.filter(utilisateur=user).select_related('livre')

    def perform_create(self, serializer):
        serializer.save(utilisateur=self.request.user)


class ProfilLecteurViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def list(self, request):
        profil, _ = ProfilLecteur.objects.get_or_create(utilisateur=request.user)
        serializer = ProfilLecteurSerializer(profil)
        return Response(serializer.data)

    def update(self, request, pk=None):
        profil, _ = ProfilLecteur.objects.get_or_create(utilisateur=request.user)
        serializer = ProfilLecteurSerializer(profil, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='favoris')
    def favoris(self, request):
        profil, _ = ProfilLecteur.objects.get_or_create(utilisateur=request.user)
        livre_id = request.data.get('livre_id')
        if not livre_id:
            return Response({'erreur': 'livre_id requis.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            livre = Livre.objects.get(pk=livre_id)
        except Livre.DoesNotExist:
            return Response({'erreur': 'Livre non trouve.'}, status=status.HTTP_404_NOT_FOUND)
        profil.livres_favoris.add(livre)
        return Response({'message': f'"{livre.titre}" ajoute aux favoris.'})