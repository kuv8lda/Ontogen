import random

class World:
    def __init__(self):
        self.state = {
            "current_room": "room_1",
            "rooms": {
                "room_1": {
                    "description": "Ты в белой комнате с мягким светом. В углу стоит деревянный стол, на полу лежит мягкий ковёр.",
                    "objects": {
                        "table": {
                            "type": "furniture", 
                            "interactable": True,
                            "description": "Простой деревянный стол с гладкой поверхностью.",
                            "location": "in room"
                        },
                        "apple": {
                            "type": "item", 
                            "location": "on table", 
                            "interactable": True,
                            "description": "Сочное красное яблоко.",
                            "held": False
                        },
                        "rug": {
                            "type": "furniture",
                            "interactable": True,
                            "description": "Мягкий синий ковёр с узором.",
                            "location": "in room"
                        }
                    },
                    "agents": {"caretaker": "present"}
                }
            }
        }
        
        self.action_results = {
            "look_default": [
                "Ты внимательно осматриваешь окружающее пространство.",
                "Твой взгляд скользит по комнате.",
                "Ты изучаешь то, что тебя окружает."
            ],
            "take_success": [
                "Ты берёшь {item}.",
                "Ты аккуратно поднимаешь {item}.",
                "{item} теперь у тебя."
            ],
            "take_fail": [
                "Ты не можешь взять {item}.",
                "{item} нельзя взять.",
                "Это не получается взять."
            ],
            "interact_success": [
                "Ты взаимодействуешь с {item}.",
                "Ты исследуешь {item}.",
                "Ты обращаешь внимание на {item}."
            ]
        }

    def get_observation(self, agent_id):
        """Возвращает текстовое описание текущего состояния для агента"""
        room = self.state["rooms"][self.state["current_room"]]
        observation = room["description"] + "\n"
        
        # Добавляем описание объектов в комнате
        objects_in_room = []
        for obj_name, obj_data in room["objects"].items():
            # Используем get() для безопасного доступа к location
            location = obj_data.get("location", "in room")  # Значение по умолчанию
            if not obj_data.get("held", False) and location == "in room":
                objects_in_room.append(obj_name)
            elif location.startswith("on "):
                objects_in_room.append(f"{obj_name} ({location})")
        
        if objects_in_room:
            observation += "\n"
        
        # Проверяем, какие объекты держит агент
        held_items = []
        for obj_name, obj_data in room["objects"].items():
            if obj_data.get("held", False):
                held_items.append(obj_name)
        
        if held_items:
            observation += "Ты держишь: " + ", ".join(held_items) + ".\n"
        
        return observation.strip()

    def step(self, agent_id, action_text):
        """Обрабатывает действие агента и возвращает результат"""
        action_text = action_text.lower().strip()
        room = self.state["rooms"][self.state["current_room"]]
        result = ""
        
        # Парсинг простых действий
        if action_text.startswith(("осмотр", "посмотр", "look", "see")):
            if "стол" in action_text or "table" in action_text:
                result = room["objects"]["table"]["description"]
            elif "яблок" in action_text or "apple" in action_text:
                result = room["objects"]["apple"]["description"]
            elif "ковёр" in action_text or "rug" in action_text:
                result = room["objects"]["rug"]["description"]
            else:
                result = random.choice(self.action_results["look_default"])
                
        elif action_text.startswith(("возь", "подни", "take", "grab")):
            if "яблок" in action_text or "apple" in action_text:
                if not room["objects"]["apple"]["held"]:
                    room["objects"]["apple"]["held"] = True
                    room["objects"]["apple"]["location"] = "held by ontogen"
                    result = random.choice(self.action_results["take_success"]).format(item="яблоко")
                else:
                    result = "Ты уже держишь яблоко."
            else:
                result = random.choice(self.action_results["take_fail"]).format(item="это")
                
        elif action_text.startswith(("полож", "отпуст", "put", "drop")):
            if "яблок" in action_text or "apple" in action_text:
                if room["objects"]["apple"]["held"]:
                    room["objects"]["apple"]["held"] = False
                    room["objects"]["apple"]["location"] = "on table"
                    result = "Ты кладёшь яблоко на стол."
                else:
                    result = "Ты не держишь яблоко."
            else:
                result = "Ты не можешь положить это."
                
        elif any(word in action_text for word in ["взаимод", "использ", "interact", "use"]):
            result = random.choice(self.action_results["interact_success"]).format(item="объект")
            
        else:
            result = "Ты пытаешься это сделать, но результат не очевиден."
        
        return result

    def add_event(self, event_text):
        """Добавляет событие в историю мира"""
        # Для Фазы 0 просто возвращаем текст, в будущем можно вести лог
        return f"Событие: {event_text}"