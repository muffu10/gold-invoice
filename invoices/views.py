import io
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from PIL import Image, UnidentifiedImageError

from .gold import get_rates
from .models import Invoice, InvoiceItem, KARATS, PAYMENT_METHODS
from .numwords import kd_in_words

Q3 = Decimal("0.001")


def q3(x):
    return x.quantize(Q3, rounding=ROUND_HALF_UP)


def _dec(value, label, default="0"):
    try:
        return Decimal((value or "").strip() or default)
    except InvalidOperation:
        raise ValueError(f"{label} is not a valid number.")


def _image_bytes(upload):
    if not upload:
        return None
    try:
        img = Image.open(upload)
        img.load()
    except (UnidentifiedImageError, OSError):
        raise ValueError("Civil ID photo is not a valid image file.")
    img = img.convert("RGB")
    img.thumbnail((1400, 1400))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=82)
    return buf.getvalue()


def _parse(request):
    P = request.POST
    header = {k: P.get(k, "").strip() for k in
              ("customer_name", "phone", "civil_id", "nationality", "payment_method", "sales_by", "beneficiary")}
    if not header["customer_name"]:
        raise ValueError("Customer name is required.")
    if not header["civil_id"]:
        raise ValueError("Civil ID is required.")
    if header["payment_method"] not in dict(PAYMENT_METHODS):
        raise ValueError("Choose a payment method.")

    names = ("description", "qty", "karat", "weight", "rate", "stone_weight", "stone_amount", "total")
    columns = [P.getlist(n) for n in names]
    items = []
    for i, row in enumerate(zip(*columns), start=1):
        desc, qty, karat, weight, rate, sw, sa, total = [(x or "").strip() for x in row]
        if not desc and not total:
            continue
        label = f"Item {i}"
        if not desc:
            raise ValueError(f"{label}: description is required.")
        if not qty.isdigit() or int(qty) < 1:
            raise ValueError(f"{label}: quantity must be a whole number, 1 or more.")
        if karat not in KARATS:
            raise ValueError(f"{label}: choose a karat.")
        weight = _dec(weight, f"{label} weight")
        rate = _dec(rate, f"{label} gold rate")
        sw = _dec(sw, f"{label} stone weight")
        sa = _dec(sa, f"{label} stone amount")
        total = _dec(total, f"{label} total amount")
        if weight <= 0 or rate <= 0 or total <= 0:
            raise ValueError(f"{label}: weight, gold rate and total amount must be above zero.")
        making = q3((total - sa - weight * rate) / weight)
        if making < 0:
            raise ValueError(f"{label}: total amount is lower than the gold value plus stones. Check the numbers.")
        items.append(dict(description=desc, qty=int(qty), karat=karat, weight=q3(weight), gold_rate=q3(rate),
                          making_charge=making, stone_weight=sw, stone_amount=q3(sa), total_amount=q3(total)))
    if not items:
        raise ValueError("Add at least one item.")
    return header, items


def _rows_from_post(P):
    names = ("description", "qty", "karat", "weight", "rate", "stone_weight", "stone_amount", "total")
    cols = [P.getlist(n) for n in names]
    return [dict(zip(names, r)) for r in zip(*cols)]


@login_required
def invoice_list(request):
    q = request.GET.get("q", "").strip()
    qs = Invoice.objects.all()
    if q:
        f = Q(customer_name__icontains=q) | Q(civil_id__icontains=q) | Q(phone__icontains=q)
        digits = q.upper().lstrip("S")
        if digits.isdigit():
            f |= Q(seq=int(digits))
        qs = qs.filter(f)
    return render(request, "invoices/list.html", {"invoices": qs[:100], "q": q})


@login_required
def invoice_create(request):
    ctx = {"karats": KARATS, "methods": PAYMENT_METHODS, "error": "", "p": {}, "rows": []}
    if request.method == "POST":
        ctx["p"] = request.POST
        ctx["rows"] = _rows_from_post(request.POST)
        try:
            header, items = _parse(request)
            front = _image_bytes(request.FILES.get("id_front"))
            back = _image_bytes(request.FILES.get("id_back"))
        except ValueError as e:
            ctx["error"] = str(e)
            return render(request, "invoices/form.html", ctx)
        with transaction.atomic():
            inv = Invoice(**header, id_front=front, id_back=back,
                          net_total=sum((i["total_amount"] for i in items), Decimal("0")))
            inv.save()
            InvoiceItem.objects.bulk_create([InvoiceItem(invoice=inv, **i) for i in items])
        return redirect("invoice_detail", pk=inv.pk)
    return render(request, "invoices/form.html", ctx)


@login_required
def invoice_detail(request, pk):
    inv = get_object_or_404(Invoice, pk=pk)
    items = list(inv.items.all())
    ctx = {
        "inv": inv,
        "items": items,
        "total_weight": sum((i.weight for i in items), Decimal("0")),
        "total_stone_weight": sum((i.stone_weight for i in items), Decimal("0")),
        "total_stone_amount": sum((i.stone_amount for i in items), Decimal("0")),
        "words": kd_in_words(inv.net_total),
        "blank_rows": range(max(0, 5 - len(items))),
    }
    return render(request, "invoices/invoice.html", ctx)


@login_required
def civil_image(request, pk, side):
    if side not in ("front", "back"):
        raise Http404
    inv = get_object_or_404(Invoice, pk=pk)
    data = inv.id_front if side == "front" else inv.id_back
    if not data:
        raise Http404
    resp = HttpResponse(bytes(data), content_type="image/jpeg")
    resp["Cache-Control"] = "private, no-store"
    return resp


@login_required
def rates_api(request):
    try:
        data = get_rates(force=request.GET.get("refresh") == "1")
        return JsonResponse({"ok": True, **data})
    except Exception as e:  # network, key, or provider errors
        return JsonResponse({"ok": False, "error": str(e)}, status=502)
