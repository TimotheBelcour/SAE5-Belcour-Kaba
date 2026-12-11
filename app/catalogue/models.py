from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Unite(models.Model):
    libelle = models.CharField("libellé", max_length=50, unique=True)

    class Meta:
        ordering = ["libelle"]
        verbose_name = "unité"
        verbose_name_plural = "unités"

    def __str__(self):
        return self.libelle


class TypeProduit(models.TextChoices):
    VEGETAL = "vegetal", "Fruit ou légume"
    LOT = "lot", "Panier ou lot"
    AUTRE_ALIMENTAIRE = "autre_alimentaire", "Autre produit alimentaire"
    NON_ALIMENTAIRE = "non_alimentaire", "Produit non alimentaire"


class Produit(models.Model):
    nom = models.CharField("nom", max_length=150)
    type = models.CharField(
        "type de produit",
        max_length=20,
        choices=TypeProduit.choices,
        default=TypeProduit.VEGETAL,
    )
    description = models.TextField("description", blank=True)
    image = models.URLField("lien de l'image", max_length=500, blank=True)
    unite = models.ForeignKey(
        Unite,
        on_delete=models.PROTECT,
        related_name="produits",
        verbose_name="unité",
    )
    prix = models.DecimalField(
        "prix (€)",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    marge = models.DecimalField(
        "marge (%)",
        max_digits=6,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Pourcentage renseigné par le Jardin.",
    )
    bio = models.BooleanField("bio", default=False)
    actif = models.BooleanField("actif", default=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "produit"
        verbose_name_plural = "produits"
        # Ces règles protègent aussi les imports qui ne passent pas par un formulaire.
        constraints = [
            models.CheckConstraint(
                condition=models.Q(prix__gte=0),
                name="catalogue_produit_prix_positif",
            ),
            models.CheckConstraint(
                condition=models.Q(marge__gte=0),
                name="catalogue_produit_marge_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(type__in=TypeProduit.values),
                name="catalogue_produit_type_valide",
            ),
        ]

    def __str__(self):
        return self.nom


class EntreeStock(models.Model):
    class Origine(models.TextChoices):
        RECOLTE = "recolte", "Récolte"
        ACHAT = "achat", "Achat"

    produit = models.ForeignKey(
        Produit,
        on_delete=models.PROTECT,
        related_name="entrees_stock",
        verbose_name="produit",
    )
    date = models.DateField("date", default=timezone.localdate)
    quantite = models.DecimalField(
        "quantité",
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
        help_text="Quantité exprimée dans l'unité du produit.",
    )
    origine = models.CharField("origine", max_length=10, choices=Origine.choices)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "entrée de stock"
        verbose_name_plural = "entrées de stock"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantite__gt=0),
                name="catalogue_entree_quantite_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(origine__in=["recolte", "achat"]),
                name="catalogue_entree_origine_valide",
            ),
        ]

    def __str__(self):
        return f"{self.produit} : {self.quantite} {self.produit.unite}"
