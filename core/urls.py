from django.urls import path

from . import views

urlpatterns = [
    # Главная
    path('', views.home, name='home'),
    
    # Регистрация
    path('register/', views.register, name='register'),
    
    # Services CRUD
    path('services/', views.service_list, name='service-list'),
    path('services/<int:pk>/', views.service_detail, name='service-detail'),
    path('services/add/', views.service_create, name='service-add'),
    path('services/<int:pk>/edit/', views.service_update, name='service-edit'),
    path('services/<int:pk>/delete/', views.service_delete, name='service-delete'),

    # Parts CRUD
    path('parts/', views.part_list, name='part-list'),
    path('parts/add/', views.part_create, name='part-add'),
    path('parts/<int:pk>/edit/', views.part_update, name='part-edit'),
    path('parts/<int:pk>/delete/', views.part_delete, name='part-delete'),
    
    # Orders
    path('orders/', views.order_list, name='order-list'),
    path('orders/add/', views.order_create, name='order-add'),
    
    # Личные кабинеты
    path('dashboard/master/', views.master_dashboard, name='master-dashboard'),
    path('dashboard/client/', views.client_dashboard, name='client-dashboard'),

    # Корзина
    path('cart/', views.cart_detail, name='cart-detail'),
    path('cart/add/<int:service_id>/', views.cart_add, name='cart-add'),
    path('cart/update/<int:item_id>/<str:action>/', views.cart_update, name='cart-update'),
    path('cart/remove/<int:item_id>/', views.cart_remove, name='cart-remove'),
    path('checkout/', views.checkout, name='checkout'),
    
    # Общие страницы
    path('news/', views.article_list, name='article-list'),
    path('news/<int:pk>/', views.article_detail, name='article-detail'),
    path('glossary/', views.glossary_list, name='glossary-list'),
    path('contacts/', views.contact_list, name='contact-list'),
    path('reviews/', views.review_list, name='review-list'),
    path('vacancies/', views.vacancy_list, name='vacancy-list'),
    path('promocodes/', views.promocode_list, name='promocode-list'),
    path('about/', views.company_info, name='company-info'),
    path('privacy/', views.privacy_policy, name='privacy-policy'),
    
    # Статистика
    path('stats/', views.stats_view, name='stats'),
]