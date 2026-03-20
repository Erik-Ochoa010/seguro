from django.urls import path
from django.views.generic import TemplateView  # <-- NUEVA IMPORTACIÓN
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('registro/', views.registro, name='registro'),
    path('login/', views.login_usuario, name='login'),
    path('buscar-eventos/', views.buscar_eventos, name='buscar_eventos'),
    path('calendario/', views.calendario, name='calendario'),
    path('api/eventos/', views.api_eventos, name='api_eventos'),
    path('crear-evento/', views.crear_evento, name='crear_evento'),
    path('editar/<int:evento_id>/', views.editar_evento, name='editar_evento'),
    path('eliminar/<int:evento_id>/', views.eliminar_evento, name='eliminar_evento'),
    path('carrito/', views.carrito, name='carrito'),
    path('logout/', views.logout_usuario, name='logout'),
    path('modificar-perfil/', views.modificar_perfil, name='modificar_perfil'),
    
    # --- NUEVA RUTA PARA EL SERVICE WORKER (PWA) ---
    path('serviceworker.js', TemplateView.as_view(template_name="serviceworker.js", content_type='application/javascript'), name='serviceworker'),
]