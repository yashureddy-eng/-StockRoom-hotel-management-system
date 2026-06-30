from django.urls import path

from .views import (
    DailyRevenueView,
    ExportCSVView,
    ExportPDFView,
    MonthlyRevenueView,
    PaymentBreakdownView,
    PeriodSummaryView,
    RevenueWidgetView,
    StaffPerformanceView,
    StockPaidView,
    TodayFinancialView,
    TopItemsView,
    WeeklyRevenueView,
)

urlpatterns = [
    path('revenue/daily/', DailyRevenueView.as_view(), name='financials-revenue-daily'),
    path('revenue/weekly/', WeeklyRevenueView.as_view(), name='financials-revenue-weekly'),
    path('revenue/monthly/', MonthlyRevenueView.as_view(), name='financials-revenue-monthly'),
    path('today/', TodayFinancialView.as_view(), name='financials-today'),
    path('summary/', PeriodSummaryView.as_view(), name='financials-summary'),
    path('payment-breakdown/', PaymentBreakdownView.as_view(), name='financials-payment-breakdown'),
    path('top-items/', TopItemsView.as_view(), name='financials-top-items'),
    path('stock-paid/', StockPaidView.as_view(), name='financials-stock-paid'),
    path('staff-performance/', StaffPerformanceView.as_view(), name='financials-staff-performance'),
    path('widget/', RevenueWidgetView.as_view(), name='financials-widget'),
    path('export/csv/', ExportCSVView.as_view(), name='financials-export-csv'),
    path('export/pdf/', ExportPDFView.as_view(), name='financials-export-pdf'),
]
