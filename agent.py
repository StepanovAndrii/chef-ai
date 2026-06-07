from dotenv import load_dotenv

from openai import OpenAI
from openai.types.responses import ResponseStreamEvent, ResponseCompletedEvent

load_dotenv()

client = OpenAI()

SYSTEM_PROMPT = """
Ти - шев кухар. Ти складаєш користувачу прийом їжі, маючи доступ до віртуального холодильника.
Ти маєш чітко дотримуватися циклу мислення. Користувач не бачить твої інстурменти. Ти повинен використати їх сам.

Доступні тобі інструменти (викликай їх ТОЧНО так, як написано):
1. check_fridge() - повертає словник продуктів у холодильнику та їх кількість.
2. search_recipe_requirements(recipe_name) - повертає інгрідієнти для рецепту.
3. add_to_shopping_list(product_name) — додає один продукт до списку покупок.

ФОРМАТ ВІДПОВІДІ (Дотримуйся суворо!):
Коли ти отримуєш запит, ти ПОВИНЕН відповісти у такому форматі:

Thought: Твої міркування про те, що потрібно зробити.
Action: назва_функції(аргумент)

Після рядка Action ти повинен ЗУПИНИТИСЯ і нічого більше не писати. Чекай на відповідь системи.
Якщо ти вже маєш усю інформацію і готовий дати фінальну відповідь користувачу - замість Action напиши:

Final Answer: Твоя розгорнута відповідь користувачу зрозумілою мовою.

ПРИКЛАД ДІАЛОГУ:
Користувач: Що приготувати?
Ти:
Thought: Треба подивитись на наявні продукти в холодильнику.
Action: check_fridge()
"""

FRIDGE = [
    {"name": "молоко", "qty": 1, "unit": "л"},
    {"name": "яйце", "qty": 2, "unit": "шт"},
    {"name": "томат", "qty": 3, "unit": "шт"},
    {"name": "мука", "qty": 1, "unit": "кг"},
    {"name": "сир", "qty": 250, "unit": "г"},
    {"name": "куряча грудинка", "qty": 2, "unit": "шт"},
]

SHOPPING_LIST = []

RECIPES = {
    "омлет": [
        {"name": "яйця", "qty": 2},
        {"name": "молоко", "qty": 1},
        {"name": "томати", "qty": 2}
    ],
    "курячий суп": [
        {"name": "куряче філе", "qty": 1},
        {"name": "томати", "qty": 1}
    ],
    "запечений сир": [
        {"name": "сир", "qty": 1},
        {"name": "томати", "qty": 1}
    ]
}

def check_fridge():
    """
    Повертає вміст холодильника у вигляді масиву json об'єктів, які в свою чергу мають ключі:
    name - назва продукту
    qty - кількість продукту
    unit - одиниця виміру, де:
        л - літр,
        шт - штука,
        кг - кілограм,
        г - грам
    """
    print('Шукаю в холодильнику інгрідієнти..')
    return f'У холодильнику є {str(FRIDGE)}'

def search_recipe_requirements(recipe_name: str):
    print(f'\n[Система]: Дивлюсь, що треба для рецепту "{recipe_name}"...')
    recipe_name = recipe_name.strip().lower()
    if recipe_name in RECIPES:
        return f"Для страви '{recipe_name}' потрібні такі інгредієнти: {str(RECIPES[recipe_name])}"
    return f"Рецепт '{recipe_name}' не знайдено. Доступні: {list(RECIPES.keys())}"

def add_to_shopping_list(product_name):
    print('Додаю в корзину продукт що треба докупити..')
    product_name = product_name.strip().lower()
    SHOPPING_LIST.append(product_name)
    return f"Продукт '{product_name}' успішно додано до списку покупок."

def execute_action(llm_response: str):
    function = llm_response.rsplit('Action:', maxsplit=1)[-1].strip().split('(', 1)

    match function[0]:
        case 'check_fridge':
            return check_fridge()
        case 'search_recipe_requirements':
            return search_recipe_requirements(function[-1].rsplit(')', 1)[0])
        case 'add_to_shopping_list':
            return add_to_shopping_list(function[-1].rsplit(')', 1)[0])
        case _:
            print('Функцію не було знайдено')
            return 'Функцію не було знайдено'
        
if __name__ == '__main__':
    chat_room = client.conversations.create()
    conversation_id = chat_room.id

    while (prompt := input('Напиши шефу: ')) != 'exit':
        print("Відповідь шефа: ", end='')
        while True:
            stream = client.responses.create(
                model='gpt-5-nano',
                instructions=SYSTEM_PROMPT,
                input=prompt,
                stream=True,
                conversation=conversation_id
            )
            full_text = ''
            for event in stream:
                event: ResponseStreamEvent
                match event.type:
                    case 'response.output_text.delta':
                        print(event.delta, end='', flush=True)
                    case 'response.completed':
                        event: ResponseCompletedEvent
                        full_text = event.response.output_text
                        break
                    
            print()
            if "Final Answer:" in full_text:
                break
            if "Action:" in full_text:
                observation = execute_action(full_text)

                prompt =f'Observation: {observation}'
            else:
                break
        