from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import Produit, TypeProduit, Unite


class CatalogueTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.unite = Unite.objects.create(libelle="kg")

    def test_le_prix_et_la_marge_conservent_leurs_decimales(self):
        produit = Produit.objects.create(
            nom="Carottes",
            unite=self.unite,
            prix=Decimal("2.35"),
            marge=Decimal("40.50"),
        )

        produit.refresh_from_db()

        self.assertEqual(produit.prix, Decimal("2.35"))
        self.assertEqual(produit.marge, Decimal("40.50"))

    def test_une_unite_utilisee_ne_peut_pas_etre_supprimee(self):
        Produit.objects.create(nom="Carottes", unite=self.unite, prix=Decimal("2.35"))

        with self.assertRaises(ProtectedError):
            self.unite.delete()

    def test_un_libelle_d_unite_ne_peut_pas_etre_enregistre_deux_fois(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Unite.objects.create(libelle="kg")

    def test_la_validation_refuse_un_prix_ou_une_marge_negative(self):
        for champ in ["prix", "marge"]:
            with self.subTest(champ=champ):
                produit = Produit(nom="Carottes", unite=self.unite, prix=Decimal("2.35"))
                setattr(produit, champ, Decimal("-0.01"))

                with self.assertRaises(ValidationError) as erreur:
                    produit.full_clean()

                self.assertIn(champ, erreur.exception.message_dict)

    def test_la_base_refuse_les_montants_negatifs_meme_sans_validation(self):
        for champ in ["prix", "marge"]:
            with self.subTest(champ=champ):
                valeurs = {"nom": "Carottes", "unite": self.unite, "prix": Decimal("2.35")}
                valeurs[champ] = Decimal("-0.01")

                with self.assertRaises(IntegrityError), transaction.atomic():
                    Produit.objects.create(**valeurs)

    def test_la_base_refuse_un_type_de_produit_inconnu(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Produit.objects.create(
                nom="Carottes",
                unite=self.unite,
                prix=Decimal("2.35"),
                type="type_inconnu",
            )


class AdministrationCatalogueTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            username="admin_catalogue",
            password="mot-de-passe-de-test",
        )
        cls.unite = Unite.objects.create(libelle="pièce")

    def setUp(self):
        self.client.force_login(self.admin)

    def test_l_administrateur_peut_creer_un_produit(self):
        reponse = self.client.post(
            reverse("admin:catalogue_produit_add"),
            {
                "nom": "Panier familial",
                "type": TypeProduit.LOT,
                "unite": self.unite.pk,
                "prix": "23.70",
                "marge": "40.00",
                "bio": "on",
                "actif": "on",
                "_save": "Enregistrer",
            },
        )

        self.assertRedirects(reponse, reverse("admin:catalogue_produit_changelist"))
        produit = Produit.objects.get(nom="Panier familial")
        self.assertEqual(produit.prix, Decimal("23.70"))
        self.assertEqual(produit.unite, self.unite)
        self.assertEqual(produit.type, TypeProduit.LOT)

    def test_un_prix_negatif_affiche_une_erreur_sans_creer_le_produit(self):
        reponse = self.client.post(
            reverse("admin:catalogue_produit_add"),
            {
                "nom": "Panier familial",
                "type": TypeProduit.LOT,
                "unite": self.unite.pk,
                "prix": "-1.00",
                "marge": "40.00",
            },
        )

        self.assertEqual(reponse.status_code, 200)
        self.assertIn("prix", reponse.context["adminform"].form.errors)
        self.assertFalse(Produit.objects.exists())

    def test_la_liste_permet_de_retrouver_les_produits_inactifs(self):
        Produit.objects.create(nom="Panier simple", unite=self.unite, prix=Decimal("13.80"))
        produit_inactif = Produit.objects.create(
            nom="Ancien panier",
            unite=self.unite,
            prix=Decimal("12.00"),
            actif=False,
        )

        reponse = self.client.get(
            reverse("admin:catalogue_produit_changelist"),
            {"actif__exact": "0"},
        )

        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(list(reponse.context["cl"].result_list), [produit_inactif])

    def test_un_utilisateur_sans_droits_ne_peut_pas_ouvrir_le_catalogue(self):
        utilisateur = get_user_model().objects.create_user(username="client_catalogue")
        self.client.force_login(utilisateur)
        adresse = reverse("admin:catalogue_produit_changelist")

        reponse = self.client.get(adresse)

        self.assertRedirects(reponse, reverse("admin:login") + "?next=" + adresse)
