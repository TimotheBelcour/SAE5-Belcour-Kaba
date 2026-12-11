from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import EntreeStock, Produit, TypeProduit, Unite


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


class EntreeStockTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        unite = Unite.objects.create(libelle="kg")
        cls.produit = Produit.objects.create(nom="Carottes", unite=unite, prix=Decimal("2.35"))
        cls.admin = get_user_model().objects.create_superuser(
            username="admin_stock", password="mot-de-passe-de-test"
        )

    def test_creation_depuis_l_administration(self):
        self.client.force_login(self.admin)
        reponse = self.client.post(
            reverse("admin:catalogue_entreestock_add"),
            {
                "produit": self.produit.pk,
                "date": "2026-12-11",
                "quantite": "2.375",
                "origine": EntreeStock.Origine.RECOLTE,
                "_save": "Enregistrer",
            },
        )

        self.assertRedirects(reponse, reverse("admin:catalogue_entreestock_changelist"))
        entree = EntreeStock.objects.get()
        self.assertEqual(entree.quantite, Decimal("2.375"))
        self.assertEqual(entree.produit, self.produit)

    def test_quantite_nulle_ou_negative_refusee_par_le_formulaire(self):
        self.client.force_login(self.admin)
        for quantite in ["0", "-1"]:
            with self.subTest(quantite=quantite):
                reponse = self.client.post(
                    reverse("admin:catalogue_entreestock_add"),
                    {
                        "produit": self.produit.pk,
                        "date": "2026-12-11",
                        "quantite": quantite,
                        "origine": EntreeStock.Origine.ACHAT,
                    },
                )
                self.assertEqual(reponse.status_code, 200)
                self.assertIn("quantite", reponse.context["adminform"].form.errors)
        self.assertFalse(EntreeStock.objects.exists())

    def test_la_base_refuse_une_quantite_invalide_ou_une_origine_inconnue(self):
        for quantite, origine in [(Decimal("0"), "achat"), (Decimal("1"), "autre")]:
            with self.subTest(quantite=quantite, origine=origine):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    EntreeStock.objects.create(
                        produit=self.produit, quantite=quantite, origine=origine
                    )

    def test_un_produit_avec_des_entrees_ne_peut_pas_etre_supprime(self):
        EntreeStock.objects.create(
            produit=self.produit, quantite=Decimal("1"), origine=EntreeStock.Origine.ACHAT
        )
        with self.assertRaises(ProtectedError):
            self.produit.delete()

    def test_liste_et_recherche_des_entrees(self):
        self.client.force_login(self.admin)
        entree = EntreeStock.objects.create(
            produit=self.produit, quantite=Decimal("1.250"), origine=EntreeStock.Origine.ACHAT
        )
        reponse = self.client.get(
            reverse("admin:catalogue_entreestock_changelist"), {"q": "Carottes"}
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(list(reponse.context["cl"].result_list), [entree])

    def test_on_ne_change_pas_l_unite_d_un_produit_avec_des_entrees(self):
        self.client.force_login(self.admin)
        autre_unite = Unite.objects.create(libelle="pièce")
        EntreeStock.objects.create(
            produit=self.produit, quantite=Decimal("2.375"), origine=EntreeStock.Origine.RECOLTE
        )
        reponse = self.client.post(
            reverse("admin:catalogue_produit_change", args=[self.produit.pk]),
            {
                "nom": self.produit.nom,
                "type": self.produit.type,
                "unite": autre_unite.pk,
                "prix": "2.35",
                "marge": "0",
                "actif": "on",
            },
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertIn("unite", reponse.context["adminform"].form.errors)
        self.produit.refresh_from_db()
        self.assertNotEqual(self.produit.unite, autre_unite)

    def test_le_recapitulatif_additionne_les_entrees_de_chaque_produit(self):
        self.client.force_login(self.admin)
        autre = Produit.objects.create(
            nom="Poireaux", unite=self.produit.unite, prix=Decimal("3.00")
        )
        for quantite in ["2.375", "1.250"]:
            EntreeStock.objects.create(
                produit=self.produit,
                quantite=Decimal(quantite),
                origine=EntreeStock.Origine.RECOLTE,
            )

        reponse = self.client.get(reverse("admin:catalogue_produit_changelist"))

        self.assertEqual(reponse.status_code, 200)
        produits = {produit.pk: produit for produit in reponse.context["cl"].result_list}
        self.assertEqual(produits[self.produit.pk].total_entrees, Decimal("3.625"))
        self.assertEqual(produits[autre.pk].total_entrees, Decimal("0.000"))
        self.assertContains(reponse, "Total des entrées")
