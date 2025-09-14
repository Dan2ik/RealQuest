# excursions/urls.py
from django.http import HttpResponse
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views
app_name = 'excursions'

urlpatterns = [
    # Старые URL-ы для обратной совместимости
    path('excursion/<int:route_id>/', views.excursion_view, name='excursion_view'),
    path('update-progress/', views.update_progress, name='update_progress'),
    
    # Новые URL-ы для системы экскурсий
    path('direction/<int:direction_id>/', views.excursion_list, name='excursion_list'),
    path('excursion-detail/<int:excursion_id>/', views.excursion_detail, name='excursion_detail'),
    path('point/<int:point_id>/', views.excursion_point_view, name='excursion_point_view'),
    path('route/<int:route_id>/', views.excursion_route_view, name='excursion_route_view'),
    
    # API-эндпоинты для AJAX
    path('api/get_departments/', views.get_departments_api, name='get_departments_api'),
    path('api/get_directions/', views.get_directions_api, name='get_directions_api'),
    path('api/submit-quiz-answers/', views.submit_quiz_answers, name='submit_quiz_answers'),
    path('api/log-scene-change/', views.log_scene_change_api, name='log_scene_change_api'),
]
