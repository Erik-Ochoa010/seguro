from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import login as auth_login, logout
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse, HttpResponseBadRequest
from django.template.loader import render_to_string
from django.utils.html import escape
from django.views.decorators.cache import never_cache
from datetime import date, datetime
from django.utils.dateparse import parse_date
from .forms import RegistroForm, EventoForm
from .models import Evento
import re
import calendar
from collections import defaultdict

# --- NUEVOS IMPORTS PARA CORREOS ---
from django.core.mail import send_mail
from django.contrib.auth.models import User
# -----------------------------------

@never_cache
def index(request):
    eventos = Evento.objects.all().order_by('fecha')
    return render(request, 'index.html', {'eventos': eventos})

@never_cache
def registro(request):
    # --- CANDADO: Si ya está logueado, lo mandamos al index ---
    if request.user.is_authenticated:
        return redirect('index')
    # ----------------------------------------------------------
    
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, 'Registro exitoso. ¡Bienvenido, Cráneo!')
            return redirect('index')
        else:
            messages.error(request, 'Hubo un error en el formulario. Por favor revisa los datos.')
    else:
        form = RegistroForm()
    return render(request, 'registro.html', {
        'register_form': form,
        'login_form': AuthenticationForm()
    })

@never_cache
def login_usuario(request):
    # --- CANDADO: Si ya está logueado, lo mandamos al index ---
    if request.user.is_authenticated:
        return redirect('index')
    # ----------------------------------------------------------
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST) 
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            messages.success(request, 'Has iniciado sesión correctamente.')
            return redirect('index')
        else:
            messages.error(request, 'Credenciales inválidas, intenta de nuevo.')
    else:
        form = AuthenticationForm(request) 
    return render(request, 'registro.html', {
        'login_form': form,
        'register_form': RegistroForm()
    })

def logout_usuario(request):
    logout(request)
    messages.success(request, 'Has cerrado sesión correctamente.')
    return redirect('index') # <-- CAMBIO APLICADO: Antes decía 'login'

# ==========================================
# VISTA PARA MODIFICAR PERFIL
# ==========================================
@login_required
@never_cache
def modificar_perfil(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', '')
        user.email = request.POST.get('email', '')
        user.save()
        messages.success(request, '¡Tu perfil ha sido actualizado exitosamente!')
        return redirect('index')
    return render(request, 'modificar_perfil.html')
# ==========================================

def es_superadmin(user):
    return user.is_superuser

@login_required
@user_passes_test(es_superadmin)
@never_cache
def crear_evento(request):
    if request.method == 'POST':
        form = EventoForm(request.POST, request.FILES)
        if form.is_valid():
            evento = form.save()
            
            # --- LÓGICA DE CORREO: NUEVO EVENTO ---
            correos = list(User.objects.values_list('email', flat=True).exclude(email=''))
            if correos:
                send_mail(
                    subject=f'🎟️ ¡Nuevo evento: {evento.titulo}!',
                    message=f'Hola,\n\nSe acaba de publicar un evento increíble.\n\n📍 Evento: {evento.titulo}\n📅 Fecha: {evento.fecha}\n\n¡Entra a Eventos Azteca para ver más detalles y asegurar tus boletos!',
                    from_email='notificaciones@eventosazteca.com',
                    recipient_list=correos,
                    fail_silently=True,
                )
            # --------------------------------------
            
            messages.success(request, 'Evento creado y notificación enviada a los usuarios.')
            return redirect('index')
        else:
            messages.error(request, 'Corrige los errores en el formulario.')
    else:
        form = EventoForm()
    return render(request, 'crear_evento.html', {'form': form})

@login_required
@user_passes_test(es_superadmin)
@never_cache
def editar_evento(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    if request.method == 'POST':
        form = EventoForm(request.POST, request.FILES, instance=evento)
        if form.is_valid():
            evento_actualizado = form.save()
            
            # --- LÓGICA DE CORREO: EVENTO MODIFICADO ---
            correos = list(User.objects.values_list('email', flat=True).exclude(email=''))
            if correos:
                send_mail(
                    subject=f'🔄 Actualización de evento: {evento_actualizado.titulo}',
                    message=f'Hola,\n\nTe avisamos que el evento "{evento_actualizado.titulo}" ha cambiado algunos de sus detalles.\n\nIngresa a tu cuenta para revisar la nueva información.',
                    from_email='notificaciones@eventosazteca.com',
                    recipient_list=correos,
                    fail_silently=True,
                )
            # -------------------------------------------
            
            messages.success(request, 'Evento actualizado y notificación de cambios enviada.')
            return redirect('index')
        else:
            messages.error(request, 'Corrige los errores en el formulario.')
    else:
        form = EventoForm(instance=evento)
    return render(request, 'editar_evento.html', {'form': form, 'evento': evento})

@login_required
@user_passes_test(es_superadmin)
@never_cache
def eliminar_evento(request, evento_id):
    evento = get_object_or_404(Evento, id=evento_id)
    if request.method == 'POST':
        evento.delete()
        messages.success(request, 'Evento eliminado exitosamente.')
        return redirect('index')
    return render(request, 'eliminar_evento.html', {'evento': evento})

@login_required
@never_cache
def carrito(request):
    return render(request, 'carrito.html')

def buscar_eventos(request):
    evento = escape(request.GET.get('evento', '').strip())
    artista = escape(request.GET.get('artista', '').strip())
    categoria = escape(request.GET.get('categoria', '').strip())
    fecha = escape(request.GET.get('fecha', '').strip())

    eventos = Evento.objects.all()

    if evento:
        eventos = eventos.filter(titulo__icontains=evento)
    if artista:
        eventos = eventos.filter(artista__icontains=artista)
    if categoria:
        eventos = eventos.filter(categoria__iexact=categoria)
    if fecha:
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', fecha):
            return HttpResponseBadRequest('Formato de fecha inválido.')
        eventos = eventos.filter(fecha=fecha)

    html = render_to_string('partials/lista_eventos.html', {'eventos': eventos, 'request': request})
    return JsonResponse({'html': html})

# -------------------------------
# VISTAS PARA EL CALENDARIO
# -------------------------------

def calendario(request):
    hoy = date.today()
    año = 2025

    eventos = Evento.objects.filter(fecha__year=año).order_by('fecha')
    eventos_por_dia = defaultdict(list)
    for evento in eventos:
        eventos_por_dia[(evento.fecha.month, evento.fecha.day)].append(evento)

    mes_inicio = hoy.month if hoy.year == año else 1
    calendario_2025 = []
    cal = calendar.Calendar(firstweekday=0) 

    for mes_num in range(mes_inicio, 13):
        nombre_mes = datetime(año, mes_num, 1).strftime('%B').capitalize()
        semanas = cal.monthdayscalendar(año, mes_num)
        calendario_2025.append({
            'mes': nombre_mes,
            'numero_mes': mes_num,
            'dias': semanas,
        })

    return render(request, 'calendario.html', {
        'hoy': hoy,
        'eventos': eventos,
        'calendario_2025': calendario_2025,
        'eventos_por_dia': dict(eventos_por_dia), 
    })

def api_eventos(request):
    start = parse_date(request.GET.get('start'))
    end = parse_date(request.GET.get('end'))

    eventos = Evento.objects.all()

    if start and end:
        eventos = eventos.filter(fecha__range=(start, end))

    data = []
    for evento in eventos:
        data.append({
            'title': evento.titulo,
            'start': str(evento.fecha),
            'description': evento.descripcion,
        })

    return JsonResponse(data, safe=False)