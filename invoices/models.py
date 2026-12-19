from django.conf import settings
from django.db import models, transaction
from django.db.models import Max

KARATS = ["24", "22", "21", "18", "999.9"]
PAYMENT_METHODS = [("LINK", "Link"), ("WAMD", "WAMD"), ("CASH", "Cash")]


class Invoice(models.Model):
    seq = models.PositiveIntegerField(unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    customer_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=30, blank=True)
    civil_id = models.CharField(max_length=30)
    nationality = models.CharField(max_length=50, default="KWT", blank=True)

    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHODS)
    sales_by = models.CharField(max_length=100, blank=True)
    beneficiary = models.CharField(max_length=200, blank=True)

    # Images live inside the database so one SQLite backup covers everything
    id_front = models.BinaryField(null=True, blank=True, editable=False)
    id_back = models.BinaryField(null=True, blank=True, editable=False)

    net_total = models.DecimalField(max_digits=12, decimal_places=3)

    class Meta:
        ordering = ["-seq"]

    @property
    def number(self):
        return f"S{self.seq}"

    def save(self, *args, **kwargs):
        if not self.seq:
            with transaction.atomic():
                last = Invoice.objects.aggregate(m=Max("seq"))["m"] or 0
                self.seq = max(last + 1, settings.INVOICE_START_NUMBER)
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.number} - {self.customer_name}"


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, related_name="items", on_delete=models.CASCADE)
    description = models.CharField(max_length=200)
    qty = models.PositiveIntegerField(default=1)
    karat = models.CharField(max_length=6, choices=[(k, k) for k in KARATS])
    weight = models.DecimalField(max_digits=10, decimal_places=3)
    gold_rate = models.DecimalField(max_digits=10, decimal_places=3)      # KWD per gram at time of sale
    making_charge = models.DecimalField(max_digits=10, decimal_places=3)  # KWD per gram, calculated
    stone_weight = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    stone_amount = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=3)

    class Meta:
        ordering = ["id"]
