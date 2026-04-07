# Varma PizzaHub - Inventory Management System

## Overview
Varma PizzaHub is a comprehensive Flask-based management system designed for pizza restaurants. Its primary purpose is to streamline inventory management, track stock levels, manage recipes, and facilitate production. Key capabilities include ingredient and finished product tracking, low stock alerts, professional recipe access, cost calculation, and label generation. The system aims to optimize restaurant operations, improve efficiency, and support data-driven decision-making for inventory and production.

## User Preferences
Preferred communication style: Simple, everyday language.
Code style: Clean, minimal implementations with streamlined error handling.
Route structure: Simple function names and direct HTML returns for basic pages.
Template design: Inline render_template_string for streamlined code structure. Modern dark theme with professional appearance (#1e1e1e background, #f4a261 accents). Grid-based card layout with hover effects for navigation. Color-coded tables with enhanced dark theme styling for status indicators.

## System Architecture

### UI/UX Decisions
- **Template Engine**: Jinja2 templates for dynamic content.
- **Styling**: Bootstrap 5 for responsive design, supplemented with custom CSS for a Swedish color scheme (primary green theme).
- **Icons**: Feather Icons for consistent visual elements.
- **Design Approach**: Modern dark theme interface with grid-based card layouts and enhanced visual appeal. Professional color scheme with hover animations and consistent styling across all pages.
- **Language**: Swedish-language interface throughout the application for native user experience.

### Technical Implementations
- **Backend Framework**: Flask (Python).
- **Architecture Pattern**: Simplified structure with inline templates using render_template_string for streamlined development.
- **Session Management**: Flask sessions for user state.
- **Logging**: Python's logging module for operational insights.
- **Data Persistence**: JSON files for all data storage, including ingredients, recipes, and prices.
- **Reporting**: PDF report generation for inventory analysis and labels.
- **QR Code Generation**: Integrated QR code creation for easy information access.
- **Email Notifications**: Low stock alerts via email.
- **Inventory Adjustment**: System for managing stock movements (delivery, disposal, second-quality).
- **Inventory Forecasting**: Smart stock level analysis with color-coded status indicators for production planning.
- **Production System**: Automated deduction of ingredients and update of finished product inventory based on recipe production.
- **Cost Calculation**: Dynamic ingredient cost calculation and pricing per pizza unit.
- **Admin Panel**: Secure, password-protected admin interface for system overview and data management.

### Feature Specifications
- **Ingredient Management**: Add, edit, view ingredients, with low stock indicators.
- **Recipe Management**: Access detailed pizza recipes with ingredients and step-by-step instructions.
- **Stock Updates**: Quick adjustments to inventory levels.
- **Automated Reporting**: Generate and email weekly inventory reports.
- **Label Generation**: Dynamic label generation for specific pizzas with batch tracking, inventory counts, and QR code placeholders.
- **Second-Quality Management**: Track and manage second-quality pizzas.
- **Logging System**: Comprehensive logging of all inventory changes.
- **Price Management**: Real-time adjustment of ingredient costs.
- **Audio-Visual Feedback**: External SVG icons and MP3 audio files with professional CSS animations and modern dark theme interface for enhanced user experience across ingredient calculator, inventory management, and label generation systems.

## External Dependencies

### Python Packages
- **Flask**: Web framework.
- **ReportLab**: PDF generation for inventory reports and ingredient calculations.
- **fpdf2**: PDF generation for labels.
- **Standard Library**: `json`, `logging`, `datetime`, `os` for core functionalities.

### Frontend Libraries
- **Bootstrap 5**: CSS framework for responsive design.
- **Feather Icons**: Icon library.

### Environment Variables
- `SESSION_SECRET`: Flask session secret key.
- `EMAIL_ADDRESS`: Gmail address for alerts.
- `EMAIL_PASSWORD`: Gmail app password for email authentication.