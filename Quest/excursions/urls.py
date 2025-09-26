# excursions/urls.py
from django.urls import path
from . import views

app_name = 'excursions'

urlpatterns = [
    # Новый путь для списка экскурсий (маршрутов) по направлению
    path('direction/<int:direction_id>/', views.route_list, name='route_list'),

    # Путь к конкретной экскурсии (маршруту)
    path('route/<int:route_id>/', views.excursion_view, name='excursion_view'),

    # Ваши API-эндпоинты
    path('api/get_departments/', views.get_departments_api, name='get_departments_api'),
    path('api/get_directions/', views.get_directions_api, name='get_directions_api'),
    path('api/submit-quiz-answers/', views.submit_quiz_answers, name='submit_quiz_answers'),
    path('api/log-scene-change/', views.log_scene_change_api, name='log_scene_change_api'),
    path('update-progress/', views.update_progress, name='update_progress'),
]