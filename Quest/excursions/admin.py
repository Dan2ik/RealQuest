from django.contrib import admin
from .models import Route, Panorama, HotSpot, ReferenceInfo, Quiz, Question, Choice, SessionLog, Excursion, ExcursionPoint, ExcursionRoute

# --- Инлайны для Тестов ---
class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 4
    min_num = 2

class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1
    min_num = 1
    inlines = [ChoiceInline]  # Вложенность инлайнов в стандартном ModelAdmin

class QuizInline(admin.StackedInline):
    model = Quiz
    extra = 1
    max_num = 1
    can_delete = True
    inlines = [QuestionInline]  # Вложенность инлайнов в стандартном ModelAdmin

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    inlines = [ChoiceInline]

@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('name', 'direction', 'first_scene')
    search_fields = ('name',)
    inlines = [QuizInline]

@admin.register(Panorama)
class PanoramaAdmin(admin.ModelAdmin):
    list_display = ('title', 'route', 'order', 'scene_id')
    list_filter = ('route',)
    search_fields = ('title', 'scene_id')
    ordering = ('route', 'order',)

@admin.register(HotSpot)
class HotSpotAdmin(admin.ModelAdmin):
    list_display = ('panorama', 'pitch', 'yaw', 'text', 'target_scene', 'type')
    list_filter = ('panorama__route', 'panorama')
    search_fields = ('text',)

@admin.register(ReferenceInfo)
class ReferenceInfoAdmin(admin.ModelAdmin):
    list_display = ('title', 'department')
    list_filter = ('department',)
    search_fields = ('title', 'content')

@admin.register(SessionLog)
class SessionLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'route', 'start_time', 'end_time', 'is_completed')
    list_filter = ('route', 'user', 'is_completed', 'start_time')
    search_fields = ('user__username', 'user__email', 'route__name')
    readonly_fields = ('start_time', 'events') # 'events' лучше сделать readonly, чтобы случайно не испортить JSON в админке

# --- Админ-классы для новых моделей экскурсий ---
class ExcursionPointInline(admin.TabularInline):
    model = ExcursionPoint
    extra = 1
    fields = ('name', 'point_type', 'description', 'order', 'is_active')

class ExcursionRouteInline(admin.TabularInline):
    model = ExcursionRoute
    extra = 1
    fields = ('name', 'description', 'start_point', 'end_point', 'order', 'is_active')

@admin.register(Excursion)
class ExcursionAdmin(admin.ModelAdmin):
    list_display = ('name', 'direction', 'is_active', 'created_at')
    list_filter = ('direction', 'is_active', 'created_at')
    search_fields = ('name', 'description', 'direction__name')
    inlines = [ExcursionPointInline, ExcursionRouteInline]
    readonly_fields = ('created_at', 'updated_at')

@admin.register(ExcursionPoint)
class ExcursionPointAdmin(admin.ModelAdmin):
    list_display = ('name', 'excursion', 'point_type', 'order', 'is_active')
    list_filter = ('excursion', 'point_type', 'is_active')
    search_fields = ('name', 'description')
    ordering = ('excursion', 'order', 'name')

@admin.register(ExcursionRoute)
class ExcursionRouteAdmin(admin.ModelAdmin):
    list_display = ('name', 'excursion', 'start_point', 'end_point', 'order', 'is_active')
    list_filter = ('excursion', 'is_active')
    search_fields = ('name', 'description')
    ordering = ('excursion', 'order', 'name')