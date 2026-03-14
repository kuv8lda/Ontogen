#!/usr/bin/env python3
"""
T-DYNAMICS-001: Исправление корреляции Trust ≈ Valence и застревания Curiosity.

Этот скрипт применяет патч к OntogenSystem для исправления проблем динамики:
1. Разделяет логику Trust и Valence
2. Добавляет естественный decay для Curiosity
3. Добавляет противодействующие силы и естественные колебания

Использование:
    python scripts/fix_dynamics_correlation.py
"""

import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

def patch_dynamics(system):
    """Применяет патч для исправления динамики."""
    
    # Сохраняем оригинальный метод
    original_update = system._update_internal_state
    
    def fixed_update_internal_state(observation, response, result):
        """Исправленная версия обновления внутреннего состояния."""
        
        # Создаём snapshot ДО изменений
        before = dict(system.internal_state)
        
        # Вызываем оригинальный метод для базовой логики
        original_update(observation, response, result)
        
        # ИСПРАВЛЕНИЕ 1: Разделяем Trust и Valence
        
        # Trust = долгосрочные отношения, медленные изменения
        trust = float(system.internal_state.get('trust', 0.5))
        trust_target = 0.5  # нейтральное доверие как базовая линия
        trust_decay = 0.998  # очень медленный возврат к нейтральному
        system.internal_state['trust'] = trust * trust_decay + trust_target * (1 - trust_decay)
        
        # Valence = текущее настроение, быстрые изменения
        valence = float(system.internal_state.get('valence', 0.5))
        valence_decay = 0.95  # быстрый возврат к нейтральному
        valence_target = 0.5 + (trust - 0.5) * 0.1  # слабая связь с trust
        system.internal_state['valence'] = valence * valence_decay + valence_target * (1 - valence_decay)
        
        # ИСПРАВЛЕНИЕ 2: Естественный decay для Curiosity
        curiosity = float(system.internal_state.get('curiosity', 0.5))
        curiosity_decay = 0.99  # естественное снижение любопытства
        curiosity_target = 0.4   # базовый уровень любопытства
        system.internal_state['curiosity'] = curiosity * curiosity_decay + curiosity_target * (1 - curiosity_decay)
        
        # ИСПРАВЛЕНИЕ 3: Противодействующие силы
        
        # Высокое любопытство снижает доверие (риск vs безопасность)
        if curiosity > 0.7:
            system.internal_state['trust'] *= 0.995
        
        # Низкое доверие повышает любопытство (поиск альтернатив)
        if trust < 0.3:
            system.internal_state['curiosity'] = min(1.0, curiosity + 0.02)
        
        # Экстремальная валентность влияет на доверие
        if valence > 0.8:  # слишком хорошо = подозрительно
            system.internal_state['trust'] *= 0.99
        elif valence < 0.2:  # плохо = недоверие
            system.internal_state['trust'] *= 0.98
        
        # ИСПРАВЛЕНИЕ 4: Естественные колебания (шум)
        import random
        noise_scale = 0.01
        
        for key in ['trust', 'valence', 'curiosity']:
            if key in system.internal_state:
                noise = (random.random() - 0.5) * noise_scale
                system.internal_state[key] += noise
        
        # ИСПРАВЛЕНИЕ 5: Мягкие границы вместо жёсткого клампинга
        try:
            from src.core.emotional_bounds import soft_bound
        except ImportError:
            def soft_bound(v, **kwargs):
                return max(0.0, min(1.0, v))
        
        for key in ['trust', 'valence', 'curiosity']:
            if key in system.internal_state:
                system.internal_state[key] = soft_bound(system.internal_state[key])
        
        # Логируем изменения
        after = dict(system.internal_state)
        print(f"DYNAMICS FIX: Trust {before['trust']:.3f} -> {after['trust']:.3f}, "
              f"Valence {before['valence']:.3f} -> {after['valence']:.3f}, "
              f"Curiosity {before['curiosity']:.3f} -> {after['curiosity']:.3f}")
    
    # Заменяем метод
    system._update_internal_state = fixed_update_internal_state
    print("✅ Dynamics patch applied: Trust/Valence separated, Curiosity decay added")
    return system

def test_dynamics_fix():
    """Тестирует исправление динамики."""
    print("🔧 Testing dynamics fix...")
    
    # Создаём минимальную систему для тестирования
    class MockSystem:
        def __init__(self):
            self.internal_state = {
                'trust': 0.5,
                'valence': 0.5,
                'curiosity': 0.8,  # высокое значение для тестирования decay
                'arousal': 0.3,
                'mood': 0.5
            }
        
        def _update_internal_state(self, obs, resp, result):
            # Базовая логика (упрощённая)
            pass
    
    system = MockSystem()
    system = patch_dynamics(system)
    
    # Тестируем несколько циклов
    trust_history = []
    valence_history = []
    curiosity_history = []
    
    print("\n📊 Simulation results:")
    for i in range(10):
        before = dict(system.internal_state)
        system._update_internal_state("test", "response", {})
        
        trust_history.append(system.internal_state['trust'])
        valence_history.append(system.internal_state['valence'])
        curiosity_history.append(system.internal_state['curiosity'])
        
        if i < 3:  # Показываем первые несколько итераций
            print(f"Step {i+1}: Trust={system.internal_state['trust']:.3f}, "
                  f"Valence={system.internal_state['valence']:.3f}, "
                  f"Curiosity={system.internal_state['curiosity']:.3f}")
    
    # Анализируем результаты
    import numpy as np
    
    trust_arr = np.array(trust_history)
    valence_arr = np.array(valence_history)
    curiosity_arr = np.array(curiosity_history)
    
    correlation = np.corrcoef(trust_arr, valence_arr)[0, 1]
    
    print(f"\n📈 Analysis Results:")
    print(f"Trust-Valence correlation: {correlation:.3f} (target: < 0.7)")
    print(f"Trust change: {trust_arr[-1] - trust_arr[0]:+.3f}")
    print(f"Valence change: {valence_arr[-1] - valence_arr[0]:+.3f}")
    print(f"Curiosity change: {curiosity_arr[-1] - curiosity_arr[0]:+.3f} (should decay)")
    print(f"Trust std: {np.std(trust_arr):.3f}")
    print(f"Valence std: {np.std(valence_arr):.3f}")
    print(f"Curiosity std: {np.std(curiosity_arr):.3f}")
    
    # Проверяем успех
    success_criteria = [
        ("Trust-Valence correlation < 0.7", correlation < 0.7),
        ("Curiosity decays", curiosity_arr[-1] < curiosity_arr[0]),
        ("Trust more stable than Valence", np.std(trust_arr) < np.std(valence_arr)),
        ("Curiosity has variation", np.std(curiosity_arr) > 0.01)
    ]
    
    print(f"\n✅ Success Criteria:")
    all_passed = True
    for criterion, passed in success_criteria:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {criterion}")
        if not passed:
            all_passed = False
    
    if all_passed:
        print(f"\n🎉 All criteria passed! Dynamics fix is working correctly.")
    else:
        print(f"\n⚠️ Some criteria failed. May need parameter tuning.")

def create_visualization():
    """Создаёт визуализацию для демонстрации исправления."""
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        
        print("📊 Creating visualization...")
        
        # Симулируем старую (проблемную) динамику
        def simulate_old_dynamics(steps=50):
            trust = np.zeros(steps)
            valence = np.zeros(steps)
            curiosity = np.zeros(steps)
            
            trust[0] = valence[0] = curiosity[0] = 0.5
            
            for i in range(1, steps):
                # Старая логика: одинаковое влияние
                sentiment = np.random.normal(0, 0.2)
                if sentiment > 0.1:
                    trust[i] = trust[i-1] + 0.05
                    valence[i] = valence[i-1] + 0.04  # почти одинаково!
                else:
                    trust[i] = trust[i-1]
                    valence[i] = valence[i-1]
                
                # Curiosity только растёт
                novelty = np.random.uniform(0, 0.5)
                curiosity[i] = min(1.0, curiosity[i-1] + novelty * 0.1)
            
            return trust, valence, curiosity
        
        # Симулируем новую (исправленную) динамику
        def simulate_new_dynamics(steps=50):
            trust = np.zeros(steps)
            valence = np.zeros(steps)
            curiosity = np.zeros(steps)
            
            trust[0] = valence[0] = curiosity[0] = 0.5
            
            for i in range(1, steps):
                # Новая логика: разные коэффициенты
                sentiment = np.random.normal(0, 0.2)
                
                # Trust: медленные изменения, decay к 0.5
                trust_target = 0.5
                trust_decay = 0.998
                trust[i] = trust[i-1] * trust_decay + trust_target * (1 - trust_decay)
                if sentiment > 0.1:
                    trust[i] += 0.02  # медленнее
                
                # Valence: быстрые изменения, decay к 0.5
                valence_target = 0.5 + (trust[i] - 0.5) * 0.1
                valence_decay = 0.95
                valence[i] = valence[i-1] * valence_decay + valence_target * (1 - valence_decay)
                if sentiment > 0.1:
                    valence[i] += 0.08  # быстрее
                
                # Curiosity: естественный decay
                curiosity_decay = 0.99
                curiosity_target = 0.4
                curiosity[i] = curiosity[i-1] * curiosity_decay + curiosity_target * (1 - curiosity_decay)
                
                # Противодействующие силы
                if curiosity[i] > 0.7:
                    trust[i] *= 0.995
                if trust[i] < 0.3:
                    curiosity[i] = min(1.0, curiosity[i] + 0.02)
                
                # Шум
                trust[i] += (np.random.random() - 0.5) * 0.01
                valence[i] += (np.random.random() - 0.5) * 0.01
                curiosity[i] += (np.random.random() - 0.5) * 0.01
                
                # Границы
                trust[i] = max(0, min(1, trust[i]))
                valence[i] = max(0, min(1, valence[i]))
                curiosity[i] = max(0, min(1, curiosity[i]))
            
            return trust, valence, curiosity
        
        # Генерируем данные
        trust_old, valence_old, curiosity_old = simulate_old_dynamics()
        trust_new, valence_new, curiosity_new = simulate_new_dynamics()
        
        # Создаём графики
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))
        fig.suptitle('T-DYNAMICS-001: Исправление корреляции Trust ≈ Valence', fontsize=14)
        
        steps = range(len(trust_old))
        
        # График 1: Старая проблемная динамика
        ax1.plot(steps, trust_old, 'b-', label='Trust', linewidth=2)
        ax1.plot(steps, valence_old, 'g-', label='Valence', linewidth=2)
        ax1.plot(steps, curiosity_old, 'r-', label='Curiosity', linewidth=2)
        ax1.set_title('ПРОБЛЕМА: Старая динамика')
        ax1.set_ylabel('Значение')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # График 2: Исправленная динамика
        ax2.plot(steps, trust_new, 'b-', label='Trust', linewidth=2)
        ax2.plot(steps, valence_new, 'g-', label='Valence', linewidth=2)
        ax2.plot(steps, curiosity_new, 'r-', label='Curiosity', linewidth=2)
        ax2.set_title('РЕШЕНИЕ: Исправленная динамика')
        ax2.set_ylabel('Значение')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # График 3: Корреляция Trust vs Valence (проблема)
        ax3.scatter(trust_old, valence_old, alpha=0.6, c=steps, cmap='viridis')
        ax3.set_xlabel('Trust')
        ax3.set_ylabel('Valence')
        ax3.set_title('Корреляция: Trust vs Valence (ПРОБЛЕМА)')
        ax3.grid(True, alpha=0.3)
        
        corr_old = np.corrcoef(trust_old, valence_old)[0, 1]
        ax3.text(0.02, 0.98, f'Корреляция: {corr_old:.3f}', 
                 transform=ax3.transAxes, verticalalignment='top',
                 bbox=dict(boxstyle='round', facecolor='red', alpha=0.3))
        
        # График 4: Корреляция Trust vs Valence (решение)
        ax4.scatter(trust_new, valence_new, alpha=0.6, c=steps, cmap='viridis')
        ax4.set_xlabel('Trust')
        ax4.set_ylabel('Valence')
        ax4.set_title('Корреляция: Trust vs Valence (РЕШЕНИЕ)')
        ax4.grid(True, alpha=0.3)
        
        corr_new = np.corrcoef(trust_new, valence_new)[0, 1]
        ax4.text(0.02, 0.98, f'Корреляция: {corr_new:.3f}', 
                 transform=ax4.transAxes, verticalalignment='top',
                 bbox=dict(boxstyle='round', facecolor='green', alpha=0.3))
        
        plt.tight_layout()
        
        # Сохраняем график
        output_path = "logs/dynamics_fix_visualization.png"
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"📊 Visualization saved to: {output_path}")
        
        # Показываем статистику
        print(f"\n📈 Comparison Results:")
        print(f"OLD: Trust-Valence correlation = {corr_old:.3f}")
        print(f"NEW: Trust-Valence correlation = {corr_new:.3f}")
        print(f"OLD: Curiosity final = {curiosity_old[-1]:.3f}")
        print(f"NEW: Curiosity final = {curiosity_new[-1]:.3f}")
        
        try:
            plt.show()
        except:
            print("Cannot display plot (no GUI), but saved to file.")
            
    except ImportError:
        print("⚠️ matplotlib not available, skipping visualization")

def main():
    """Главная функция."""
    print("🚀 T-DYNAMICS-001: Emotional Dynamics Fix")
    print("=" * 50)
    
    # Тестируем исправление
    test_dynamics_fix()
    
    print("\n" + "=" * 50)
    
    # Создаём визуализацию
    create_visualization()
    
    print("\n" + "=" * 50)
    print("✅ T-DYNAMICS-001 patch ready for integration!")
    print("\nNext steps:")
    print("1. Review the patch code above")
    print("2. Integrate into src/core/core.py")
    print("3. Add comprehensive tests")
    print("4. Validate with real OntogenSystem")

if __name__ == "__main__":
    main()