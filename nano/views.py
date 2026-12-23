from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.db.models import F, Sum
from django.utils import timezone
from django import forms
from datetime import datetime

from .models import Product, Sale, SaleItem


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
def sign_in(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('home')
    else:
        form = AuthenticationForm(request)
    return render(request, 'nano/sign_in.html', {'form': form})


def sign_up(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'nano/sign_up.html', {'form': form})


def logout_view(request):
    auth_logout(request)
    return redirect('sign_in')


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@login_required
def home(request):
    today = timezone.now().date()
    todays_sales = Sale.objects.filter(sale_date__date=today)
    todays_total = todays_sales.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    low_stock = Product.objects.filter(stock__lte=F('low_stock_threshold')).order_by('stock')
    recent = Sale.objects.all().order_by('-sale_date')[:10]
    return render(request, 'nano/home.html', {
        'todays_count': todays_sales.count(),
        'todays_total': todays_total,
        'low_stock': low_stock,
        'recent': recent,
    })


# ---------------------------------------------------------------------------
# Point of Sale
# ---------------------------------------------------------------------------
@login_required
def pos(request):
    products = Product.objects.all().order_by('name')
    cart = request.session.get('cart', {})

    if request.method == 'POST':
        action = request.POST.get('action')
        pid = str(request.POST.get('product_id'))
        if action in ('add', 'inc'):
            cart[pid] = cart.get(pid, 0) + 1
        elif action == 'dec':
            if cart.get(pid, 0) > 1:
                cart[pid] -= 1
            else:
                cart.pop(pid, None)
        elif action == 'remove':
            cart.pop(pid, None)
        elif action == 'clear':
            cart = {}
        elif action == 'complete':
            return complete_sale(request, cart)
        request.session['cart'] = cart
        return redirect('pos')

    cart_items, cart_total = build_cart(cart)
    return render(request, 'nano/pos.html', {
        'products': products,
        'cart_items': cart_items,
        'cart_total': cart_total,
    })


def build_cart(cart):
    items, total = [], 0
    for pid, qty in cart.items():
        try:
            p = Product.objects.get(id=int(pid))
        except (Product.DoesNotExist, ValueError):
            continue
        line = p.price * qty
        items.append({'product': p, 'qty': qty, 'line_total': line})
        total += line
    return items, total


def complete_sale(request, cart):
    if not cart:
        messages.error(request, "Cart is empty.")
        return redirect('pos')

    sale_items, total = [], 0
    for pid, qty in cart.items():
        try:
            p = Product.objects.get(id=int(pid))
        except (Product.DoesNotExist, ValueError):
            continue
        qty = int(qty)
        if p.stock < qty:
            messages.error(request, f"Not enough stock for {p.name}.")
            return redirect('pos')
        line = p.price * qty
        sale_items.append((p, qty, line))
        total += line

    sale = Sale.objects.create(
        total_amount=total,
        payment_method=request.POST.get('payment_method', 'cash'),
        processed_by=request.user if request.user.is_authenticated else None,
    )
    for p, qty, line in sale_items:
        SaleItem.objects.create(
            sale=sale, product=p, quantity=qty, unit_price=p.price, line_total=line
        )
        p.stock -= qty
        p.save()

    request.session['cart'] = {}
    messages.success(request, f"Sale #{sale.id} completed — R{total}")
    return redirect('sales')


# ---------------------------------------------------------------------------
# Products / Inventory
# ---------------------------------------------------------------------------
@login_required
def products(request):
    q = request.GET.get('q', '')
    qs = Product.objects.all().order_by('name')
    if q:
        qs = qs.filter(name__icontains=q)
    low_ids = list(
        Product.objects.filter(stock__lte=F('low_stock_threshold')).values_list('id', flat=True)
    )
    return render(request, 'nano/products.html', {'products': qs, 'q': q, 'low_ids': low_ids})


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'price', 'category', 'stock', 'low_stock_threshold', 'barcode']


@login_required
def product_add(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Product added.")
            return redirect('products')
    else:
        form = ProductForm()
    return render(request, 'nano/product_form.html', {'form': form, 'title': 'Add Product'})


@login_required
def product_edit(request, pk):
    p = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=p)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated.")
            return redirect('products')
    else:
        form = ProductForm(instance=p)
    return render(request, 'nano/product_form.html', {'form': form, 'title': 'Edit Product'})


@login_required
def product_delete(request, pk):
    if request.method == 'POST':
        p = get_object_or_404(Product, pk=pk)
        p.delete()
        messages.success(request, "Product deleted.")
    return redirect('products')


# ---------------------------------------------------------------------------
# Sales history
# ---------------------------------------------------------------------------
@login_required
def sales(request):
    date_str = request.GET.get('date')
    qs = Sale.objects.all().order_by('-sale_date')
    selected_date = None
    if date_str:
        try:
            selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            qs = qs.filter(sale_date__date=selected_date)
        except ValueError:
            pass
    total = qs.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    return render(request, 'nano/sales.html', {
        'sales': qs[:200],
        'total': total,
        'date': date_str,
        'selected_date': selected_date,
    })
