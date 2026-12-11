from django import forms
from django.contrib import admin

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
    list_display = ["nom", "type", "unite", "prix", "marge", "bio", "actif"]
    list_filter = ["type", "unite", "bio", "actif"]
    search_fields = ["nom"]
    # Charge les unités avec les produits pour éviter une requête par ligne.
    list_select_related = ["unite"]


@admin.register(EntreeStock)
class EntreeStockAdmin(admin.ModelAdmin):
    list_display = ["date", "produit", "quantite", "unite", "origine"]
    list_filter = ["origine", "date"]
    search_fields = ["produit__nom"]
    list_select_related = ["produit__unite"]

    @admin.display(description="Unité")
    def unite(self, entree):
        return entree.produit.unite
