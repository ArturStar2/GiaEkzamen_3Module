from django.shortcuts import render, redirect
from django.db.models import Q
from .models import User, Product, Supplier, Manufacturer, Category, Order
from decimal import Decimal
from django.contrib import messages
from django.shortcuts import get_object_or_404
import os
from django.conf import settings

def guest_products(request):
    products = Product.objects.all()

    for product in products:
        if product.discount > 0:
            product.final_price = product.price - (
                product.price * Decimal(product.discount) / 100
            )
        else:
            product.final_price = product.price

    return render(request, 'guest_products.html', {
        'products': products
    })

def login_view(request):
    if request.method == 'POST':
        login = request.POST.get('login')
        password = request.POST.get('password')

        try:
            user = User.objects.get(login=login, password=password)
            role_name = user.role.name

            if role_name == 'Администратор':
                request.session['role'] = 'admin'
                return redirect('admin_page')
            elif role_name == 'Менеджер':
                request.session['role'] = 'manager'
                return redirect('manager_page')
            elif role_name == 'Авторизированный клиент':
                return redirect('client_page')

        except User.DoesNotExist:
            messages.error(
                request,
                "Ошибка авторизации.\n"
                "Неверный логин или пароль.\n"
                "Проверьте правильность введённых данных."
            )
            return redirect('login')

    return render(request, 'login.html')


def admin_page(request):
    products = Product.objects.all()

    # поиск
    query = request.GET.get('q')
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(article__icontains=query) |
            Q(unit__icontains=query) |
            Q(category__name__icontains=query) |
            Q(manufacturer__name__icontains=query) |
            Q(supplier__name__icontains=query)
        )

    # сортировка по складу
    sort = request.GET.get('sort')
    if sort == 'asc':
        products = products.order_by('stock')
    elif sort == 'desc':
        products = products.order_by('-stock')

    # расчет цены
    for product in products:
        if product.discount > 0:
            product.final_price = product.price - (
                product.price * Decimal(product.discount) / 100
            )
        else:
            product.final_price = product.price

    # фильтр по поставщику
    supplier_id = request.GET.get('supplier')
    if supplier_id:
        products = products.filter(supplier_id=supplier_id)

    suppliers = Supplier.objects.all()

    return render(request, 'admin.html', {'products': products, 'suppliers': suppliers})

# добавление товара (только админ)
def add_product(request):
    if request.session.get('role') != 'admin':
        messages.warning(request, "Доступ запрещён. Добавлять товары может только администратор.")
        return redirect('admin_page')

    if request.method == 'POST':
        try:
            price = float(request.POST['price'])
            stock = int(request.POST['stock'])

            if price < 0:
                raise ValueError("Цена не может быть отрицательной.")
            if stock < 0:
                raise ValueError("Количество не может быть отрицательным.")

            new_id = str(int(Product.objects.count()) + 1)

            photo = request.FILES.get('photo')

            # если фото не загружено — ставим заглушку
            photo_name = "zaglushka.png"

            if photo:
                from PIL import Image
                img = Image.open(photo)
                img = img.resize((300, 200))

                photo_name = f"{new_id}.png"
                img.save(os.path.join(settings.BASE_DIR, 'static/products', photo_name))

            Product.objects.create(
                article=new_id,
                name=request.POST['name'],
                unit=request.POST['unit'],
                price=price,
                supplier_id=request.POST['supplier'],
                manufacturer_id=request.POST['manufacturer'],
                category_id=request.POST['category'],
                discount=request.POST['discount'],
                stock=stock,
                description=request.POST['description'],
                photo=photo_name
            )

            messages.success(request, "Товар успешно добавлен.")
            return redirect('admin_page')

        except Exception as e:
            messages.error(request, f"Ошибка добавления: {str(e)}")
            return redirect('add_product')

    return render(request, 'product_form.html', {
        'suppliers': Supplier.objects.all(),
        'manufacturers': Manufacturer.objects.all(),
        'categories': Category.objects.all(),
        'mode': 'add'
    })

# редактирование (только админ)
def edit_product(request, pk):
    if request.session.get('role') != 'admin':
        messages.warning(request, "Редактирование доступно только администратору.")
        return redirect('admin_page')

    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        try:
            price = float(request.POST['price'])
            stock = int(request.POST['stock'])

            if price < 0:
                raise ValueError("Цена не может быть отрицательной.")
            if stock < 0:
                raise ValueError("Количество не может быть отрицательным.")

            product.name = request.POST['name']
            product.unit = request.POST['unit']
            product.price = price
            product.discount = request.POST['discount']
            product.stock = stock
            product.description = request.POST['description']
            product.supplier_id = request.POST['supplier']
            product.manufacturer_id = request.POST['manufacturer']
            product.category_id = request.POST['category']

            photo = request.FILES.get('photo')
            if photo:
                old_path = os.path.join(settings.BASE_DIR, 'static/products', product.photo)
                if os.path.exists(old_path):
                    os.remove(old_path)

                from PIL import Image
                img = Image.open(photo)
                img = img.resize((300, 200))
                photo_name = f"{product.article}.png"
                img.save(os.path.join(settings.BASE_DIR, 'static/products', photo_name))
                product.photo = photo_name

            product.save()
            messages.success(request, "Товар успешно обновлён.")
            return redirect('admin_page')

        except Exception as e:
            messages.error(request, f"Ошибка редактирования: {str(e)}")

    return render(request, 'product_form.html', {
        'product': product,
        'suppliers': Supplier.objects.all(),
        'manufacturers': Manufacturer.objects.all(),
        'categories': Category.objects.all(),
        'mode': 'edit'
    })

# удаление если нет в заказах (только админ)
def delete_product(request, pk):
    if request.session.get('role') != 'admin':
        messages.warning(request, "Удаление доступно только администратору.")
        return redirect('admin_page')

    product = get_object_or_404(Product, pk=pk)

    if Order.objects.filter(product=product).exists():
        messages.error(
            request,
            "Удаление невозможно.\n"
            "Товар присутствует в заказах.\n"
            "Сначала удалите связанные заказы."
        )
        return redirect('admin_page')

    product.delete()
    messages.success(request, "Товар успешно удалён.")
    return redirect('admin_page')

def manager_page(request):
    products = Product.objects.all()

    query = request.GET.get('q')
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(article__icontains=query) |
            Q(unit__icontains=query) |
            Q(category__name__icontains=query) |
            Q(manufacturer__name__icontains=query) |
            Q(supplier__name__icontains=query)
        )

    sort = request.GET.get('sort')
    if sort == 'asc':
        products = products.order_by('stock')
    elif sort == 'desc':
        products = products.order_by('-stock')

    for product in products:
        if product.discount > 0:
            product.final_price = product.price - (
                product.price * Decimal(product.discount) / 100
            )
        else:
            product.final_price = product.price

        # фильтр по поставщику
        supplier_id = request.GET.get('supplier')
        if supplier_id:
            products = products.filter(supplier_id=supplier_id)

        suppliers = Supplier.objects.all()

        return render(request, 'manager.html', {'products': products, 'suppliers': suppliers})


def client_page(request):
    return render(request, 'client.html')