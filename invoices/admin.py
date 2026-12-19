from django.contrib import admin
from .models import Invoice, InvoiceItem


class ItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("number", "customer_name", "civil_id", "net_total", "created_at")
    search_fields = ("customer_name", "civil_id", "phone")
    inlines = [ItemInline]
    readonly_fields = ("seq",)
