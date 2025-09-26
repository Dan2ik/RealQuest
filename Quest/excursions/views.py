from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
# Импортируем только те модели, которые существуют в вашем файле models.py
from .models import Route, Panorama, HotSpot, ReferenceInfo, Quiz, Question, Choice, SessionLog
from academic_structure.models import Department, Direction
from django.db.models import Prefetch
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
from django.utils import timezone

# --- НОВОЕ ПРЕДСТАВЛЕНИЕ ДЛЯ СПИСКА МАРШРУТОВ (ЭКСКУРСИЙ) ---

@login_required
def route_list(request, direction_id):
    """
    Отображает список всех доступных маршрутов (экскурсий) для
    выбранного направления. Это заменяет view 'excursion_list'.
    """
    direction = get_object_or_404(Direction, id=direction_id)
    # Ищем все объекты Route, связанные с этим направлением
    routes = Route.objects.filter(direction=direction).order_by('name')

    context = {
        'direction': direction,
        'routes': routes,
    }
    return render(request, 'excursions/route_list.html', context)


# --- ОСНОВНОЕ ПРЕДСТАВЛЕНИЕ ДЛЯ ПРОСМОТРА МАРШРУТА ---
# Ваше старое представление excursion_view теперь является основной точкой входа
# для просмотра конкретной экскурсии (маршрута).

@login_required
def excursion_view(request, route_id):
    """
    Отображает страницу конкретного маршрута (экскурсии) с панорамами и тестом.
    """
    route = get_object_or_404(
        Route.objects.select_related('direction__department').prefetch_related(
            Prefetch(
                'panoramas',
                queryset=Panorama.objects.order_by('order').prefetch_related('hotspots')
            ),
            Prefetch(
                'quiz_for_route',
                queryset=Quiz.objects.prefetch_related(
                    Prefetch(
                        'questions',
                        queryset=Question.objects.order_by('order').prefetch_related('choices')
                    )
                )
            )
        ),
        id=route_id
    )

    actual_first_scene_id = route.first_scene
    actual_first_scene_title = "Начальная сцена не определена"
    panoramas_on_route = list(route.panoramas.all())

    if not actual_first_scene_id and panoramas_on_route:
        actual_first_scene_id = panoramas_on_route[0].scene_id

    scenes_for_pannellum = {}
    if panoramas_on_route:
        for panorama in panoramas_on_route:
            scene_id = panorama.scene_id
            if scene_id == actual_first_scene_id:
                actual_first_scene_title = panorama.title

            hotspots_for_pannellum = []
            for hotspot_obj in panorama.hotspots.all():
                hotspot_data = {
                    "pitch": hotspot_obj.pitch,
                    "yaw": hotspot_obj.yaw,
                    "text": hotspot_obj.text,
                }
                if hotspot_obj.target_scene:
                    hotspot_data["type"] = "scene"
                    hotspot_data["sceneId"] = hotspot_obj.target_scene.scene_id
                    if hotspot_obj.target_pitch is not None:
                        hotspot_data["targetPitch"] = hotspot_obj.target_pitch
                    if hotspot_obj.target_yaw is not None:
                        hotspot_data["targetYaw"] = hotspot_obj.target_yaw
                elif hotspot_obj.type == 'info' and hotspot_obj.tooltip_func_name:
                    hotspot_data["type"] = "info"
                    hotspot_data["clickHandlerFunc"] = hotspot_obj.tooltip_func_name
                    hotspot_data["clickHandlerArgs"] = {"hotspotId": hotspot_obj.id, "text": hotspot_obj.text}
                hotspots_for_pannellum.append(hotspot_data)

            scenes_for_pannellum[scene_id] = {
                "title": panorama.title,
                "type": "equirectangular",
                "panorama": panorama.image.url,
                "hotSpots": hotspots_for_pannellum,
                # Текст для оверлея, если указан
                "overlayText": panorama.overlay_text if hasattr(panorama, 'overlay_text') and panorama.overlay_text else None,
                # ДОБАВЛЕНА ЭТА СТРОКА:
                # Проверяем наличие слова "коридор" в названии панорамы (без учета регистра)
                "is_corridor": 'коридор' in panorama.title.lower()
            }

    config = {
        "default": {
            "firstScene": actual_first_scene_id,
            "autoLoad": True,
            "sceneFadeDuration": 1000
        },
        "scenes": scenes_for_pannellum
    }

    session_log, created = SessionLog.objects.get_or_create(
        user=request.user,
        route=route,
        is_completed=False,
        defaults={'start_time': timezone.now()}
    )

    if created:
        initial_event = {
            "timestamp": timezone.now().isoformat(),
            "type": "excursion_started",
            "message": f"Экскурсия '{route.name}' начата.",
            "scene_id": actual_first_scene_id,
            "scene_title": actual_first_scene_title
        }
        session_log.events.append(initial_event)
        session_log.save()

    department_info = None
    department_reference_infos = []
    if route.direction and route.direction.department:
        department_info = route.direction.department
        department_reference_infos = ReferenceInfo.objects.filter(
            department=department_info
        ).order_by('title')

    quiz_data_for_js = None
    if hasattr(route, 'quiz_for_route'):
        single_quiz = route.quiz_for_route
        questions_qs = single_quiz.questions.all()
        quiz_json = {
            'id': single_quiz.pk,
            'title': single_quiz.title,
            'description': single_quiz.description,
            'questions': [
                {
                    'id': q.id,
                    'question_text': q.question_text,
                    'choices': [{'id': c.id, 'choice_text': c.choice_text} for c in q.choices.all()]
                } for q in questions_qs
            ]
        }
        quiz_data_for_js = quiz_json

    auditoriums_list = []
    other_panoramas_list = []

    # Группируем панорамы по наличию слова "аудитория" в названии (без учета регистра)
    for p in panoramas_on_route:
        panorama_data = {'sceneId': p.scene_id, 'title': p.title}
        if 'аудитория' in p.title.lower():
            auditoriums_list.append(panorama_data)
        else:
            other_panoramas_list.append(panorama_data)

    panoramas_grouped_for_js = {
        'auditoriums': auditoriums_list,
        'others': other_panoramas_list
    }

    # Обновляем контекст, передавая новую сгруппированную структуру
    context = {
        'route': route,
        'pannellum_config': config,
        'department_info': department_info,
        'department_reference_infos': department_reference_infos,
        'quiz_data_for_js': quiz_data_for_js,
        'session_log_id': session_log.id,
        # Используем новую переменную и сериализуем ее в JSON
        'panoramas_grouped_for_js': json.dumps(panoramas_grouped_for_js)
    }
    return render(request, 'excursions/excursion.html', context)


# --- API ЭНДПОИНТЫ (ОСТАЮТСЯ БЕЗ ИЗМЕНЕНИЙ) ---

@login_required
@require_POST
@csrf_exempt
def log_scene_change_api(request):
    try:
        data = json.loads(request.body)
        session_log_id = data.get('session_log_id')
        scene_id = data.get('scene_id')
        scene_title = data.get('scene_title')

        if not all([session_log_id, scene_id, scene_title]):
            return JsonResponse({'status': 'error', 'message': 'Missing data'}, status=400)

        session_log = SessionLog.objects.get(id=session_log_id, user=request.user)
        event = {
            "timestamp": timezone.now().isoformat(),
            "type": "scene_change",
            "scene_id": scene_id,
            "scene_title": scene_title
        }
        session_log.events.append(event)
        session_log.save(update_fields=['events'])
        return JsonResponse({'status': 'success', 'message': 'Scene change logged'})

    except SessionLog.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Session log not found or access denied'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)
    except Exception as e:
        print(f"Error in log_scene_change_api: {e}")
        return JsonResponse({'status': 'error', 'message': 'An unexpected error occurred'}, status=500)


@login_required
@csrf_exempt
def submit_quiz_answers(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST requests are allowed'}, status=405)
    try:
        data = json.loads(request.body)
        quiz_id = data.get('quiz_id')
        user_answers = data.get('answers')
        session_log_id = data.get('session_log_id')

        if not quiz_id or not user_answers:
            return JsonResponse({'error': 'Missing quiz_id or answers'}, status=400)

        quiz = get_object_or_404(Quiz, pk=quiz_id)
        score = 0
        total_questions = 0
        results_for_log = []
        detailed_results_for_response = []

        for question_id, submitted_choice_id in user_answers.items():
            try:
                question = Question.objects.get(id=question_id, quiz=quiz)
                total_questions += 1
                correct_choice = question.choices.filter(is_correct=True).first()
                is_correct = bool(correct_choice and str(correct_choice.id) == str(submitted_choice_id))
                if is_correct:
                    score += 1

                detailed_results_for_response.append({
                    'question_id': question.id, 'question_text': question.question_text,
                    'submitted_choice_id': submitted_choice_id,
                    'correct_choice_id': correct_choice.id if correct_choice else None,
                    'is_correct': is_correct
                })
                results_for_log.append({
                    'question_id': question.id, 'submitted_choice_id': submitted_choice_id, 'is_correct': is_correct
                })
            except Question.DoesNotExist:
                continue

        percentage = (score / total_questions * 100) if total_questions > 0 else 0

        if session_log_id:
            try:
                log_entry = SessionLog.objects.get(id=session_log_id, user=request.user)
                log_entry.events.append({
                    "timestamp": timezone.now().isoformat(), "type": "quiz_submitted", "quiz_id": quiz_id,
                    "quiz_title": quiz.title, "score": score, "total_questions": total_questions,
                    "percentage": percentage, "answers_summary": results_for_log
                })
                # Можно добавить логику завершения маршрута
                # log_entry.is_completed = True
                # log_entry.end_time = timezone.now()
                log_entry.save()
            except SessionLog.DoesNotExist:
                print(f"Warning: SessionLog with id {session_log_id} not found for quiz submission.")

        return JsonResponse({
            'success': True, 'quiz_id': quiz_id, 'score': score,
            'total_questions': total_questions, 'percentage': percentage,
            'results': detailed_results_for_response
        })

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        print(f"Error in submit_quiz_answers: {e}")
        return JsonResponse({'error': 'An unexpected error occurred'}, status=500)


def get_departments_api(request):
    institute_id = request.GET.get('institute_id')
    if not institute_id:
        return JsonResponse({'error': 'Missing institute_id'}, status=400)
    departments = Department.objects.filter(institute_id=institute_id).order_by('name')
    return JsonResponse([{'id': dep.id, 'name': dep.name} for dep in departments], safe=False)


def get_directions_api(request):
    department_id = request.GET.get('department_id')
    if not department_id:
        return JsonResponse([], safe=False)
    directions = Direction.objects.filter(department_id=department_id).order_by('name')
    return JsonResponse([{'id': direc.id, 'name': direc.name} for direc in directions], safe=False)


def update_progress(request):
    return HttpResponse("OK")
@login_required
def route_list(request, direction_id):
    """
    Отображает список всех доступных маршрутов (экскурсий) для
    выбранного направления.
    """
    direction = get_object_or_404(Direction, id=direction_id)
    # ИЗМЕНЕНИЕ: Добавляем prefetch_related для оптимизации подсчета панорам в шаблоне
    routes = Route.objects.filter(direction=direction).prefetch_related('panoramas').order_by('name')

    context = {
        'direction': direction,
        'routes': routes,
    }
    return render(request, 'excursions/route_list.html', context)