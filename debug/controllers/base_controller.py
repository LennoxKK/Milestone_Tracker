# debug/controllers/base_controller.py
from flask import request, jsonify
from functools import wraps

class BaseController:
    """Base controller with common functionality"""
    
    def __init__(self, app, db):
        self.app = app
        self.db = db
    
    def register_route(self, rule, endpoint, view_func, **options):
        """Register a route with the Flask app"""
        self.app.add_url_rule(rule, endpoint, view_func, **options)
    
    def require_auth(self, f):
        """Decorator to require authentication"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Add your authentication logic here
            # For now, just pass through
            return f(*args, **kwargs)
        return decorated_function
    
    def json_response(self, data, status=200):
        """Helper for JSON responses"""
        return jsonify(data), status
    
    def error_response(self, message, status=400):
        """Helper for error responses"""
        return jsonify({'error': message}), status
    """Base controller with common functionality"""
    
    def __init__(self, app, db):
        self.app = app
        self.db = db
    
    def register_route(self, rule, endpoint, view_func, **options):
        """Register a route with the Flask app"""
        self.app.add_url_rule(rule, endpoint, view_func, **options)
    
    def require_auth(self, f):
        """Decorator to require authentication"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Add your authentication logic here
            # For now, just pass through
            return f(*args, **kwargs)
        return decorated_function
    
    def json_response(self, data, status=200):
        """Helper for JSON responses"""
        return jsonify(data), status
    
    def error_response(self, message, status=400):
        """Helper for error responses"""
        return jsonify({'error': message}), status