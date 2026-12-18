from datetime import date

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models


def validate_age_18(birth_date):
    today = date.today()
    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    if age < 18:
        raise ValidationError('Возраст должен быть не менее 18 лет')

phone_validator = RegexValidator(
    regex=r'^\+375 \(2[59]\) \d{3}-\d{2}-\d{2}$',
    message='Формат: +375 (29) XXX-XX-XX'
)


# ───── Справочники ─────

class ServiceType(models.Model):
    name = models.CharField('Тип услуги', max_length=100)

    class Meta:
        verbose_name = 'Тип услуги'
        verbose_name_plural = 'Типы услуг'

    def __str__(self):
        return self.name


class CarType(models.Model):
    name = models.CharField('Тип авто', max_length=100)

    class Meta:
        verbose_name = 'Тип авто'
        verbose_name_plural = 'Типы авто'

    def __str__(self):
        return self.name


class Specialization(models.Model):
    name = models.CharField('Специализация', max_length=100)

    class Meta:
        verbose_name = 'Специализация'
        verbose_name_plural = 'Специализации'

    def __str__(self):
        return self.name


# ───── ДОБАВЛЯЕМ ЗАПЧАСТИ ─────

class PartType(models.Model):
    """Виды запчастей"""
    name = models.CharField('Вид запчасти', max_length=100)

    class Meta:
        verbose_name = 'Вид запчасти'
        verbose_name_plural = 'Виды запчастей'

    def __str__(self):
        return self.name


class Part(models.Model):
    """Запчасти"""
    name = models.CharField('Название', max_length=200)
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2,
                                validators=[MinValueValidator(0)])
    part_type = models.ForeignKey(PartType, on_delete=models.CASCADE,
                                  verbose_name='Вид')
    quantity = models.IntegerField('Количество на складе', default=0,
                                   validators=[MinValueValidator(0)])

    class Meta:
        verbose_name = 'Запчасть'
        verbose_name_plural = 'Запчасти'

    def __str__(self):
        return f'{self.name} ({self.price} руб.)'


# ───── Основные сущности ─────

class Service(models.Model):
    name = models.CharField('Название', max_length=200)
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2,
                                validators=[MinValueValidator(0)])
    service_type = models.ForeignKey(ServiceType, on_delete=models.CASCADE,
                                     verbose_name='Тип')

    class Meta:
        verbose_name = 'Услуга'
        verbose_name_plural = 'Услуги'

    def __str__(self):
        return f'{self.name} ({self.price} руб.)'


class Master(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE,
                                verbose_name='Пользователь')
    phone = models.CharField('Телефон', max_length=20, validators=[phone_validator])
    birth_date = models.DateField('Дата рождения', validators=[validate_age_18])
    specializations = models.ManyToManyField(Specialization, verbose_name='Специализации')
    photo = models.ImageField('Фото', upload_to='masters/', blank=True)

    class Meta:
        verbose_name = 'Мастер'
        verbose_name_plural = 'Мастера'

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Client(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE,
                                verbose_name='Пользователь')
    phone = models.CharField('Телефон', max_length=20, validators=[phone_validator])
    birth_date = models.DateField('Дата рождения', validators=[validate_age_18])
    car_type = models.ForeignKey(CarType, on_delete=models.SET_NULL,
                                 null=True, blank=True, verbose_name='Тип авто')

    class Meta:
        verbose_name = 'Клиент'
        verbose_name_plural = 'Клиенты'

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Order(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('in_progress', 'В работе'),
        ('done', 'Выполнен'),
    ]
    client = models.ForeignKey(Client, on_delete=models.CASCADE,
                               verbose_name='Клиент')
    master = models.ForeignKey(Master, on_delete=models.CASCADE,
                               verbose_name='Мастер')
    services = models.ManyToManyField(Service, verbose_name='Услуги')
    parts = models.ManyToManyField(Part, verbose_name='Запчасти', blank=True)  # ← ДОБАВЛЕНО
    status = models.CharField('Статус', max_length=20,
                              choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField('Создан', auto_now_add=True)

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'

    def __str__(self):
        return f'Заказ #{self.pk} — {self.client}'

    def total_price(self):
        """Полная стоимость: услуги + запчасти"""
        services_total = sum(s.price for s in self.services.all())
        parts_total = sum(p.price for p in self.parts.all())
        return services_total + parts_total


# ───── Общие страницы ─────

class Article(models.Model):
    title = models.CharField('Заголовок', max_length=200)
    summary = models.CharField('Краткое содержание', max_length=300)
    content = models.TextField('Полный текст')
    image = models.ImageField('Картинка', upload_to='articles/', blank=True)
    published = models.DateTimeField('Опубликовано', auto_now_add=True)

    class Meta:
        verbose_name = 'Статья'
        verbose_name_plural = 'Статьи'
        ordering = ['-published']

    def __str__(self):
        return self.title


class GlossaryEntry(models.Model):
    question = models.CharField('Вопрос/термин', max_length=300)
    answer = models.TextField('Ответ/определение')
    added_at = models.DateField('Дата добавления', auto_now_add=True)

    class Meta:
        verbose_name = 'Термин'
        verbose_name_plural = 'Словарь терминов'

    def __str__(self):
        return self.question


class Contact(models.Model):
    name = models.CharField('Имя', max_length=100)
    role = models.CharField('Должность', max_length=200)
    phone = models.CharField('Телефон', max_length=20, validators=[phone_validator])
    email = models.EmailField('Email')
    photo = models.ImageField('Фото', upload_to='contacts/', blank=True)

    class Meta:
        verbose_name = 'Сотрудник'
        verbose_name_plural = 'Контакты'

    def __str__(self):
        return self.name


class Review(models.Model):
    author_name = models.CharField('Имя', max_length=100)
    rating = models.IntegerField('Оценка', validators=[MinValueValidator(1)])
    text = models.TextField('Текст отзыва')
    date = models.DateField('Дата', auto_now_add=True)

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'

    def __str__(self):
        return f'{self.author_name} — {self.rating}★'


class Vacancy(models.Model):
    title = models.CharField('Должность', max_length=200)
    description = models.TextField('Описание')

    class Meta:
        verbose_name = 'Вакансия'
        verbose_name_plural = 'Вакансии'

    def __str__(self):
        return self.title


class PromoCode(models.Model):
    code = models.CharField('Промокод', max_length=50, unique=True)
    discount = models.IntegerField('Скидка %', validators=[MinValueValidator(1)])
    is_active = models.BooleanField('Активен', default=True)

    class Meta:
        verbose_name = 'Промокод'
        verbose_name_plural = 'Промокоды'

    def __str__(self):
        return f'{self.code} — {self.discount}%'


class CompanyInfo(models.Model):
    text = models.TextField('Текст о компании')
    quote = models.TextField('Цитата директора', blank=True)
    video_url = models.URLField('Ссылка на видео', blank=True,
                                help_text='Прямая ссылка на mp4 или YouTube-embed')
    certificate = models.TextField('Текст сертификата', blank=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)

    class Meta:
        verbose_name = 'О компании'
        verbose_name_plural = 'О компании'

    def __str__(self):
        return 'Информация о компании'


class Partner(models.Model):
    """Компании-партнёры"""
    name = models.CharField('Название', max_length=200)
    logo = models.ImageField('Логотип', upload_to='partners/')
    website = models.URLField('Сайт')

    class Meta:
        verbose_name = 'Партнёр'
        verbose_name_plural = 'Партнёры'
        ordering = ['name']

    def __str__(self):
        return self.name


class Cart(models.Model):
    """Корзина — привязана к сессии."""
    session_key = models.CharField('Ключ сессии', max_length=40, unique=True)
    created_at = models.DateTimeField('Создана', auto_now_add=True)

    class Meta:
        verbose_name = 'Корзина'
        verbose_name_plural = 'Корзины'

    def __str__(self):
        return f'Корзина {self.session_key}'

    def total(self):
        return sum(item.subtotal() for item in self.items.all())

    def items_count(self):
        return sum(item.quantity for item in self.items.all())


class CartItem(models.Model):
    """Позиция корзины."""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items',
                             verbose_name='Корзина')
    service = models.ForeignKey(Service, on_delete=models.CASCADE,
                                verbose_name='Услуга')
    quantity = models.PositiveIntegerField('Количество', default=1,
                                           validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = 'Позиция корзины'
        verbose_name_plural = 'Позиции корзины'
        unique_together = ('cart', 'service')

    def __str__(self):
        return f'{self.service.name} × {self.quantity}'

    def subtotal(self):
        return self.service.price * self.quantity


class CompanyHistory(models.Model):
    """История компании по годам."""
    year = models.PositiveIntegerField('Год')
    title = models.CharField('Событие', max_length=200)
    description = models.TextField('Описание')

    class Meta:
        verbose_name = 'Событие истории'
        verbose_name_plural = 'История компании'
        ordering = ['year']

    def __str__(self):
        return f'{self.year} — {self.title}'


class CompanyRequisites(models.Model):
    """Реквизиты компании."""
    key = models.CharField('Параметр', max_length=100)
    value = models.CharField('Значение', max_length=200)

    class Meta:
        verbose_name = 'Реквизит'
        verbose_name_plural = 'Реквизиты'

    def __str__(self):
        return f'{self.key}: {self.value}'