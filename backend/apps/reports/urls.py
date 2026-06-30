from django.urls import path

from .views import (
    DefectReportView,
    LowStockReportView,
    ReorderSuggestionsView,
    ReportExportCSVView,
    SummaryReportView,
    WasteReportView,
)

urlpatterns = [
    path('summary/', SummaryReportView.as_view(), name='report-summary'),
    path('defects/', DefectReportView.as_view(), name='report-defects'),
    path('waste/', WasteReportView.as_view(), name='report-waste'),
    path('low-stock/', LowStockReportView.as_view(), name='report-low-stock'),
    path('reorder-suggestions/', ReorderSuggestionsView.as_view(), name='report-reorder-suggestions'),
    path('export/csv/', ReportExportCSVView.as_view(), name='report-export-csv'),
]
