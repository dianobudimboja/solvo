from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin

from .models import Job, Proposal, Review, ServiceRequest


class ProposalInline(admin.TabularInline):
    model = Proposal
    extra = 0
    readonly_fields = ["provider", "price", "status", "created_at"]


@admin.register(ServiceRequest)
class ServiceRequestAdmin(GISModelAdmin):
    list_display = ["title", "client", "category", "status", "created_at"]
    list_filter = ["status", "category__parent"]
    search_fields = ["title", "client__phone"]
    inlines = [ProposalInline]


@admin.register(Job)
class JobAdmin(GISModelAdmin):
    list_display = ["id", "category", "client", "provider", "status", "price", "created_at"]
    list_filter = ["status", "category__parent"]
    search_fields = ["client__phone", "provider__display_name"]
    readonly_fields = ["accepted_at", "started_at", "completed_at", "cancelled_at"]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["job", "author", "target", "rating", "created_at"]
    list_filter = ["rating"]
