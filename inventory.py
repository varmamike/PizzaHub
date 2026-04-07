import json
import logging
from datetime import datetime
from typing import List, Dict, Optional

class InventoryManager:
    """Manages pizza restaurant inventory using JSON file storage"""
    
    def __init__(self, filename='inventory.json'):
        self.filename = filename
        self.logger = logging.getLogger(__name__)
        self._ensure_file_exists()
    
    def _ensure_file_exists(self):
        """Create inventory file if it doesn't exist"""
        try:
            with open(self.filename, 'r', encoding='utf-8') as f:
                json.load(f)
        except FileNotFoundError:
            self.logger.info(f"Creating new inventory file: {self.filename}")
            self._save_data({"ingredients": [], "next_id": 1})
        except json.JSONDecodeError:
            self.logger.error(f"Invalid JSON in {self.filename}, recreating file")
            self._save_data({"ingredients": [], "next_id": 1})
    
    def _load_data(self) -> Dict:
        """Load data from JSON file"""
        try:
            with open(self.filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            self.logger.error(f"Error loading data: {e}")
            return {"ingredients": [], "next_id": 1}
    
    def _save_data(self, data: Dict) -> bool:
        """Save data to JSON file"""
        try:
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            self.logger.error(f"Error saving data: {e}")
            return False
    
    def get_all_ingredients(self) -> List[Dict]:
        """Get all ingredients from inventory"""
        data = self._load_data()
        return data.get("ingredients", [])
    
    def get_ingredient(self, ingredient_id: int) -> Optional[Dict]:
        """Get a specific ingredient by ID"""
        ingredients = self.get_all_ingredients()
        for ingredient in ingredients:
            if ingredient.get('id') == ingredient_id:
                return ingredient
        return None
    
    def ingredient_exists(self, name: str) -> bool:
        """Check if ingredient with given name already exists"""
        ingredients = self.get_all_ingredients()
        return any(ing['name'].lower() == name.lower() for ing in ingredients)
    
    def add_ingredient(self, name: str, unit: str, stock: int, min_stock: int = 10) -> bool:
        """Add a new ingredient to inventory"""
        data = self._load_data()
        
        new_ingredient = {
            "id": data.get("next_id", 1),
            "name": name,
            "unit": unit,
            "stock": stock,
            "min_stock": min_stock,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        data["ingredients"].append(new_ingredient)
        data["next_id"] = data.get("next_id", 1) + 1
        
        success = self._save_data(data)
        if success:
            self.logger.info(f"Added ingredient: {name}")
        return success
    
    def update_ingredient(self, ingredient_id: int, name: str, unit: str, stock: int, min_stock: int) -> bool:
        """Update an existing ingredient"""
        data = self._load_data()
        
        for ingredient in data["ingredients"]:
            if ingredient.get('id') == ingredient_id:
                ingredient.update({
                    "name": name,
                    "unit": unit,
                    "stock": stock,
                    "min_stock": min_stock,
                    "updated_at": datetime.now().isoformat()
                })
                success = self._save_data(data)
                if success:
                    self.logger.info(f"Updated ingredient: {name}")
                return success
        
        return False
    
    def update_stock(self, ingredient_id: int, new_stock: int) -> bool:
        """Update only the stock level of an ingredient"""
        data = self._load_data()
        
        for ingredient in data["ingredients"]:
            if ingredient.get('id') == ingredient_id:
                ingredient["stock"] = new_stock
                ingredient["updated_at"] = datetime.now().isoformat()
                success = self._save_data(data)
                if success:
                    self.logger.info(f"Updated stock for ingredient ID {ingredient_id} to {new_stock}")
                return success
        
        return False
    
    def delete_ingredient(self, ingredient_id: int) -> bool:
        """Delete an ingredient from inventory"""
        data = self._load_data()
        
        original_count = len(data["ingredients"])
        data["ingredients"] = [ing for ing in data["ingredients"] if ing.get('id') != ingredient_id]
        
        if len(data["ingredients"]) < original_count:
            success = self._save_data(data)
            if success:
                self.logger.info(f"Deleted ingredient ID: {ingredient_id}")
            return success
        
        return False
    
    def get_low_stock_ingredients(self) -> List[Dict]:
        """Get all ingredients with low stock levels"""
        ingredients = self.get_all_ingredients()
        return [ing for ing in ingredients if ing['stock'] <= ing.get('min_stock', 10)]
