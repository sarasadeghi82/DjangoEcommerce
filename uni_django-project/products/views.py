from django.shortcuts import render, get_object_or_404, redirect
from .models import Product, Category, Brand, Comment
from accounts.decorators import role_required, login_required
from orders.cart import Cart
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.views.decorators.http import require_POST



def product_list(request):
    products = Product.objects.all()
    categories = Category.objects.all()

    category_slug = request.GET.get('category')      # query string   { 'category' = 'laptop' }
    if category_slug: 
        products = products.filter(category__slug=category_slug) # objects's field's field 

    context = {
        'products': products,
        'categories': categories,
    }
    return render(request, 'products/product_list.html', context)



def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = Cart(request)
    cart_quantity = cart.get_quantity(product)
    context = {
        'product': product,
        'cart_quantity': cart_quantity,
        'comments': product.comments.select_related('user'),
    }
    return render(request, 'products/product_detail.html', context)



@role_required('admin', 'staff')
def product_create(request):
    if request.method == 'POST':
        Product.objects.create(
            name=request.POST.get('name'),
            category_id=request.POST.get('category') or None,        # '' or None 
            brand_id=request.POST.get('brand') or None,
            price=request.POST.get('price'),
            stock=request.POST.get('stock') or 0,
            description=request.POST.get('description', ''),
            image=request.FILES.get('image'),
            created_by=request.user,
        )
        return redirect('products:list')

    context = {'categories': Category.objects.all(), 'brands': Brand.objects.all()}
    return render(request, 'products/product_form.html', context)



@role_required('admin', 'staff')
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        product.name = request.POST.get('name')
        product.category_id = request.POST.get('category') or None
        product.brand_id = request.POST.get('brand') or None
        product.price = request.POST.get('price')
        product.stock = request.POST.get('stock') or 0
        product.description = request.POST.get('description', '')
        if request.FILES.get('image'):
            product.image = request.FILES.get('image')
        product.save()
        return redirect('products:list')

    context = {'product': product, 'categories': Category.objects.all(), 'brands': Brand.objects.all()}
    return render(request, 'products/product_form.html', context)



@role_required('admin', 'staff')
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        return redirect('products:list')
    return render(request, 'products/product_confirm_delete.html', {'product': product})



@login_required
@require_POST
def comment_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    body = request.POST.get('body', '').strip()
    if body:
        Comment.objects.create(product=product, user=request.user, body=body[:1000])
    return redirect(reverse('products:detail', args=[product.pk]) + '#comments')



@login_required
@require_POST
def comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if comment.user != request.user and request.user.role not in ('admin', 'staff'):
        raise PermissionDenied
    product_pk = comment.product_id
    comment.delete()
    return redirect(reverse('products:detail', args=[product_pk]) + '#comments')