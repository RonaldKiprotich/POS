import json
import uuid
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import Category, Products, Sales, salesItems


CENT = Decimal("0.01")


def money(value):
    amount = Decimal(str(value))
    if not amount.is_finite():
        raise InvalidOperation("Amount must be finite.")
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def error_response(message, status=400):
    return JsonResponse({"status": "failed", "msg": message}, status=status)


@require_POST
def login_user(request):
    username = request.POST.get("username", "").strip()
    password = request.POST.get("password", "")
    if not username or not password:
        return error_response("Enter your username and password.")
    user = authenticate(request, username=username, password=password)
    if user is None or not user.is_active:
        return error_response("Incorrect username or password.", 401)
    login(request, user)
    return JsonResponse({"status": "success"})


@login_required
@require_POST
def logoutuser(request):
    logout(request)
    return redirect("login")


@login_required
def home(request):
    today = timezone.localdate()
    today_sales = Sales.objects.filter(date_added__date=today)
    context = {
        "page_title": "Dashboard",
        "categories": Category.objects.count(),
        "products": Products.objects.count(),
        "transaction": today_sales.count(),
        "total_sales": today_sales.aggregate(total=Sum("grand_total"))["total"] or 0,
    }
    return render(request, "posApp/home.html", context)


@login_required
def category(request):
    return render(request, "posApp/category.html", {
        "page_title": "Category List",
        "category": Category.objects.order_by("name"),
    })


@login_required
def manage_category(request):
    category_obj = None
    category_id = request.GET.get("id")
    if category_id:
        category_obj = get_object_or_404(Category, pk=category_id)
    return render(request, "posApp/manage_category.html", {"category": category_obj})


@login_required
@require_POST
def save_category(request):
    name = request.POST.get("name", "").strip()
    description = request.POST.get("description", "").strip()
    status = request.POST.get("status", "1")
    category_id = request.POST.get("id", "").strip()
    if not name or not description or status not in ("0", "1"):
        return error_response("Provide a category name, description and valid status.")
    category_obj = get_object_or_404(Category, pk=category_id) if category_id else Category()
    category_obj.name = name
    category_obj.description = description
    category_obj.status = int(status)
    category_obj.save()
    messages.success(request, "Category saved successfully.")
    return JsonResponse({"status": "success"})


@login_required
@require_POST
def delete_category(request):
    category_obj = get_object_or_404(Category, pk=request.POST.get("id"))
    if Products.objects.filter(category_id=category_obj).exists():
        return error_response("Move or delete this category's products before deleting the category.")
    category_obj.delete()
    messages.success(request, "Category deleted successfully.")
    return JsonResponse({"status": "success"})


@login_required
def products(request):
    product_list = Products.objects.select_related("category_id").order_by("name")
    return render(request, "posApp/products.html", {
        "page_title": "Product List",
        "products": product_list,
    })


@login_required
def manage_products(request):
    product_obj = None
    product_id = request.GET.get("id")
    if product_id:
        product_obj = get_object_or_404(Products, pk=product_id)
    return render(request, "posApp/manage_product.html", {
        "product": product_obj,
        "categories": Category.objects.filter(status=1).order_by("name"),
    })


@login_required
@require_POST
def save_product(request):
    data = request.POST
    code = data.get("code", "").strip()
    name = data.get("name", "").strip()
    description = data.get("description", "").strip()
    category_id = data.get("category_id", "")
    status = data.get("status", "1")
    product_id = data.get("id", "").strip()
    try:
        price = money(data.get("price", ""))
    except (InvalidOperation, ValueError):
        return error_response("Enter a valid product price.")
    if not code or not name or not description:
        return error_response("Product code, name and description are required.")
    if product_id and not product_id.isdigit():
        return error_response("Invalid product identifier.")
    if price < 0 or price > Decimal("9999999999.99") or status not in ("0", "1"):
        return error_response("Enter a non-negative price and valid status.")
    if Products.objects.filter(code__iexact=code).exclude(pk=product_id or None).exists():
        return error_response("A product with this code already exists.")
    category_obj = get_object_or_404(Category, pk=category_id, status=1)
    product_obj = get_object_or_404(Products, pk=product_id) if product_id else Products()
    product_obj.code = code
    product_obj.name = name
    product_obj.description = description
    product_obj.category_id = category_obj
    product_obj.price = price
    product_obj.status = int(status)
    product_obj.save()
    messages.success(request, "Product saved successfully.")
    return JsonResponse({"status": "success"})


@login_required
@require_POST
def delete_product(request):
    product_obj = get_object_or_404(Products, pk=request.POST.get("id"))
    if salesItems.objects.filter(product_id=product_obj).exists():
        product_obj.status = 0
        product_obj.save(update_fields=["status", "date_updated"])
        messages.success(request, "Product was archived because it appears in past sales.")
    else:
        product_obj.delete()
        messages.success(request, "Product deleted successfully.")
    return JsonResponse({"status": "success"})


@login_required
def pos(request):
    active_products = Products.objects.filter(status=1).order_by("name")
    product_json = [
        {"id": product.pk, "name": product.name, "price": str(product.price)}
        for product in active_products
    ]
    return render(request, "posApp/pos.html", {
        "page_title": "Point of Sale",
        "products": active_products,
        "product_json": product_json,
    })


@login_required
def checkout_modal(request):
    try:
        grand_total = money(request.GET.get("grand_total", "0"))
    except (InvalidOperation, ValueError):
        grand_total = Decimal("0.00")
    return render(request, "posApp/checkout.html", {"grand_total": grand_total})


@login_required
@require_POST
def save_pos(request):
    product_ids = request.POST.getlist("product_id[]")
    quantities = request.POST.getlist("qty[]")
    tax_input = request.POST.get("tax", "0")
    tendered_input = request.POST.get("tendered_amount", "0")

    if not product_ids or len(product_ids) != len(quantities):
        return error_response("Add at least one valid product to the sale.")
    try:
        tax_rate = Decimal(tax_input)
        tendered = money(tendered_input)
        parsed_quantities = [Decimal(value) for value in quantities]
    except (InvalidOperation, TypeError, ValueError):
        return error_response("The tax, quantity or payment amount is invalid.")
    if not tax_rate.is_finite() or tax_rate < 0 or tax_rate > 100:
        return error_response("Tax must be between 0 and 100 percent.")
    if tendered < 0 or tendered > Decimal("9999999999.99"):
        return error_response("Enter a valid tendered amount.")
    if any(not quantity.is_finite() or quantity <= 0 or quantity > Decimal("999999999.999") for quantity in parsed_quantities):
        return error_response("Every product quantity must be greater than zero.")

    try:
        with transaction.atomic():
            products_by_id = {
                str(product.pk): product
                for product in Products.objects.select_for_update().filter(
                    pk__in=product_ids, status=1
                )
            }
            if len(products_by_id) != len(set(product_ids)):
                return error_response("One or more selected products are unavailable.")

            line_items = []
            subtotal = Decimal("0.00")
            for product_id, quantity in zip(product_ids, parsed_quantities):
                product = products_by_id[product_id]
                unit_price = money(product.price)
                line_total = money(unit_price * quantity)
                if line_total > Decimal("9999999999.99"):
                    return error_response("The transaction total exceeds the supported limit.")
                subtotal += line_total
                if subtotal > Decimal("9999999999.99"):
                    return error_response("The transaction total exceeds the supported limit.")
                line_items.append((product, unit_price, quantity, line_total))

            subtotal = money(subtotal)
            tax_amount = money(subtotal * tax_rate / Decimal("100"))
            grand_total = money(subtotal + tax_amount)
            if grand_total > Decimal("9999999999.99"):
                return error_response("The transaction total exceeds the supported limit.")
            if tendered < grand_total:
                return error_response("The amount tendered is less than the total payable.")

            sale = Sales.objects.create(
                code="POS-{}-{}".format(
                    timezone.now().strftime("%Y%m%d"),
                    uuid.uuid4().hex[:8].upper(),
                ),
                sub_total=subtotal,
                tax=tax_rate,
                tax_amount=tax_amount,
                grand_total=grand_total,
                tendered_amount=tendered,
                amount_change=money(tendered - grand_total),
            )
            for product, unit_price, quantity, line_total in line_items:
                salesItems.objects.create(
                    sale_id=sale,
                    product_id=product,
                    price=unit_price,
                    qty=quantity,
                    total=line_total,
                )
    except (InvalidOperation, ValueError):
        return error_response("The sale could not be processed. Check the entered values.")
    messages.success(request, "Sale {} was recorded.".format(sale.code))
    return JsonResponse({"status": "success", "sale_id": sale.pk, "code": sale.code})


@login_required
def salesList(request):
    sales = Sales.objects.order_by("-date_added").prefetch_related("salesitems_set")
    sale_data = []
    for sale in sales:
        item_count = sale.salesitems_set.count()
        sale_data.append({
            "id": sale.pk,
            "code": sale.code,
            "date_added": sale.date_added,
            "grand_total": sale.grand_total,
            "tax": sale.tax,
            "tax_amount": sale.tax_amount,
            "item_count": item_count,
        })
    return render(request, "posApp/sales.html", {
        "page_title": "Sales Transactions",
        "sale_data": sale_data,
    })


@login_required
@require_GET
def receipt(request):
    sale = get_object_or_404(Sales, pk=request.GET.get("id"))
    items = salesItems.objects.filter(sale_id=sale).select_related("product_id")
    return render(request, "posApp/receipt.html", {
        "transaction": sale,
        "salesItems": items,
    })


@login_required
@require_POST
def delete_sale(request):
    sale = get_object_or_404(Sales, pk=request.POST.get("id"))
    sale.delete()
    messages.success(request, "Sale record deleted successfully.")
    return JsonResponse({"status": "success"})
