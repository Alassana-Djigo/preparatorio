from django.contrib import admin

from academics.admin import ProvenanceAdmin

from .models import Syllabus, SyllabusItem, Topic


class SyllabusItemInline(admin.TabularInline):
    model = SyllabusItem
    extra = 0
    fields = ("position", "official_label", "official_text", "topic")
    autocomplete_fields = ("topic",)


@admin.register(Syllabus)
class SyllabusAdmin(ProvenanceAdmin):
    list_display = ("name", "admission_cycle", "origin", "verification_status")
    list_select_related = ("admission_cycle__institution",)
    search_fields = ("name", "admission_cycle__institution__name")
    autocomplete_fields = ("admission_cycle",)
    inlines = (SyllabusItemInline,)


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "grade", "parent", "position")
    list_filter = ("subject", "grade")
    list_select_related = ("subject", "parent")
    search_fields = ("title",)
    autocomplete_fields = ("subject", "parent")
