from decimal import Decimal

from django import forms
from django.contrib import admin
from django.db.models import DecimalField, Sum, Value
from django.db.models.functions import Coalesce

from .models import EntreeStock, Produit, Unite


class ProduitAdminForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = ["nom", "type", "description", "image", "unite", "prix", "marge", "bio", "actif"]

    def clean_unite(self):
        unite = self.cleaned_data["unite"]
        if self.instance.pk and self.instance.unite_id != unite.pk:
            if self.instance.entrees_stock.exists():
                raise forms.ValidationError(
                    "L'unité ne peut pas être modifiée : ce produit a des entrées de stock."
                )
        return unite


@admin.register(Unite)
class UniteAdmin(admin.ModelAdmin):
    list_display = ["libelle"]
    search_fields = ["libelle"]


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    form = ProduitAdminForm
    list_display = ["nom", "type", "unite", "total_recu", "prix", "marge", "bio", "actif"]
    list_filter = ["type", "unite", "bio", "actif"]
    search_fields = ["nom"]
    # Charge les unités avec les produits pour éviter une requête par ligne.
    list_select_related = ["unite"]

    def get_queryset(self, request):
        # Le total est calculé dans la même requête pour tous les produits affichés.
        produits = super().get_queryset(request)
        return produits.annotate(
            total_entrees=Coalesce(
                Sum("entrees_stock__quantite"),
                Value(Decimal("0.000")),
                output_field=DecimalField(max_digits=16, decimal_places=3),
            )
        )

    @admin.display(description="Total des entrées", ordering="total_entrees")
    def total_recu(self, produit):
        return produit.total_entrees


@admin.register(EntreeStock)
class EntreeStockAdmin(admin.ModelAdmin):
    list_display = ["date", "produit", "quantite", "unite", "origine"]
    list_filter = ["origine", "date"]
    search_fields = ["produit__nom"]
    list_select_related = ["produit__unite"]

    @admin.display(description="Unité")
    def unite(self, entree):
        return entree.produit.unite
