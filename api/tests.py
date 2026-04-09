from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth.models import User
from .models import Auteur, Livre

class AuteurTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_superuser('testuser', 'test@test.com', 'testpass')
        self.auteur = Auteur.objects.create(nom='Victor Hugo', nationalite='Française')

    def test_liste_auteurs(self):
        response = self.client.get('/api/auteurs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_creer_auteur_sans_token(self):
        response = self.client.post('/api/auteurs/', {'nom': 'Molière'})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_creer_auteur_avec_token(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/auteurs/', {'nom': 'Molière', 'nationalite': 'Française'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class LivreTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_superuser('testuser2', 'test2@test.com', 'testpass')
        self.auteur = Auteur.objects.create(nom='Albert Camus', nationalite='Française')

    def test_liste_livres(self):
        response = self.client.get('/api/livres/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_creer_livre_avec_token(self):
        self.client.force_authenticate(user=self.user)
        data = {
            'titre': "L'Étranger",
            'isbn': '9782070360024',
            'annee_publication': 1942,
            'categorie': 'roman',
            'auteur': self.auteur.id
        }
        response = self.client.post('/api/livres/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
