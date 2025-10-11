"""Model Manager - Handles LLM model loading and management"""
import time
import asyncio

class ModelConfig:
    def __init__(self, model_id, name, size_mb, parameters, quantization, memory_required_mb):
        self.model_id = model_id
        self.name = name
        self.size_mb = size_mb
        self.parameters = parameters
        self.quantization = quantization
        self.memory_required_mb = memory_required_mb

class ModelManager:
    def __init__(self):
        self.models = {
            'tinyllama-1.1b': ModelConfig(
                'tinyllama-1.1b',
                'TinyLLaMA 1.1B',
                650,
                '1.1B',
                'Q4_K_M',
                1200
            ),
            'phi-2': ModelConfig(
                'phi-2',
                'Phi-2',
                1500,
                '2.7B',
                'Q4_0',
                2500
            ),
            'mistral-7b-mini': ModelConfig(
                'mistral-7b-mini',
                'Mistral 7B Mini',
                3700,
                '7B',
                'Q4_K_M',
                5000
            )
        }
        
        self.current_model = None
        self.is_loading = False
        self.status = 'uninitialized'
        self.load_time = None
    
    def get_available_models(self):
        """Get list of all available models"""
        return list(self.models.values())
    
    def get_model(self, model_id):
        """Get model by ID"""
        return self.models.get(model_id)
    
    def load_model(self, model_id):
        """Load a model (simulated with delay)"""
        if self.is_loading:
            raise Exception('Model loading already in progress')
        
        model = self.get_model(model_id)
        if not model:
            raise Exception(f'Model not found: {model_id}')
        
        self.is_loading = True
        self.status = 'loading'
        
        try:
            # Simulate model loading with delay based on size
            load_time = max(1.0, model.size_mb / 100)
            time.sleep(load_time)
            
            self.current_model = model
            self.status = 'ready'
            self.load_time = load_time
            
            return {
                'success': True,
                'model': {
                    'id': model.model_id,
                    'name': model.name,
                    'parameters': model.parameters
                },
                'loaded_at': time.time()
            }
        except Exception as e:
            self.status = 'error'
            raise e
        finally:
            self.is_loading = False
    
    def unload_model(self):
        """Unload current model"""
        if self.current_model:
            model = self.current_model
            self.current_model = None
            self.status = 'uninitialized'
            return model
        return None
    
    def get_current_model(self):
        """Get currently loaded model"""
        return self.current_model
    
    def is_model_loaded(self):
        """Check if model is loaded and ready"""
        return self.current_model is not None and self.status == 'ready'
    
    def get_status(self):
        """Get model status"""
        return {
            'status': self.status,
            'is_loading': self.is_loading,
            'current_model': {
                'id': self.current_model.model_id,
                'name': self.current_model.name,
                'parameters': self.current_model.parameters
            } if self.current_model else None,
            'load_time': self.load_time
        }
    
    def validate_model(self, model_id, available_memory_mb):
        """Validate model compatibility"""
        model = self.get_model(model_id)
        if not model:
            return {'valid': False, 'errors': ['Model not found']}
        
        errors = []
        if model.memory_required_mb > available_memory_mb:
            errors.append(f'Model requires {model.memory_required_mb}MB, but only {available_memory_mb}MB available')
        
        return {'valid': len(errors) == 0, 'errors': errors}
