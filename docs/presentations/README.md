# Мастерская презентаций

Папка `docs/presentations` — корень переиспользуемого комплекта. Здесь хранятся правила для Codex, бриф, дизайн-система, шаблоны планирования, исходники и автоматизация. Для хакатона открывайте [описание Scooter Rebalancing на английском](../PROJECT_OVERVIEW.md), [английский визуальный гайд](VISUAL_STYLE_GUIDE.md) и [входные материалы](materials/README.md).

## Материалы текущей защиты

Для «Scooters Where They’re Needed» заполнены [бриф](BRIEF.md), [outline](planning/OUTLINE.md), [storyboard с готовым текстом](planning/STORYBOARD.md), [английская речь](planning/SPEAKER_NOTES.md), [разбор референсов](planning/REFERENCE_ANALYSIS.md) и [инструкция демонстрации](materials/HACKATHON_EVIDENCE.md).

Готовые файлы защиты: [редактируемый PowerPoint](output/FitnessGuysSolution.pptx) и [PDF для Moodle](output/FitnessGuysSolution.PDF). Полный сценарий выступления и запасные кадры доступны в [заметках](planning/SPEAKER_NOTES.md) и [инструкции демонстрации](materials/HACKATHON_EVIDENCE.md#live-demo).

Копии пустых шаблонов для будущих проектов находятся в [planning/templates](planning/templates).

## Где что хранится

| Место | Что добавлять |
| --- | --- |
| [references/](references/README.md) | Визуальные примеры, страницы, приоритет применения и сведения о происхождении. Уже прикреплённые файлы перечислены в индексе. |
| [materials/](materials/README.md) | Лекции, документы, результаты, статистика, исходные материалы и подтверждение утверждений. |
| [BRIEF.md](BRIEF.md) | Тема, цель, аудитория, контекст, язык, требования, источники, формы сдачи и ограничения. |
| [planning/](planning) | [Анализ референсов](planning/REFERENCE_ANALYSIS.md), [структура](planning/OUTLINE.md), [storyboard](planning/STORYBOARD.md), [речь](planning/SPEAKER_NOTES.md). |
| [assets/](assets) | Изображения, иконки, диаграммы, графики, шрифты и данные, подготовленные к вставке. |
| [src/](src) | Общая тема, компоненты, композиции, отдельные модули и порядок слайдов. |
| [scripts/](scripts) | Локальная сборка, проверка структуры, экспорт, рендер и контактная таблица. |
| [previews/](previews), [output/](output) | Промежуточные изображения и финальные результаты. В Git из готовых экспортов включены два файла текущей защиты. |

## Начать новую презентацию

1. Добавьте предметные материалы и референсы в соответствующие папки. Если исходники ограничены в доступе, укажите это в их описании.
2. Для новой темы возьмите [пустой бриф](planning/templates/BRIEF.md) и заполните его. Если число слайдов или длительность не указаны, оставьте поля открытыми и учитывайте фактический регламент. Изменяемые настройки по умолчанию — 16:9, Dark Tech, English, PPTX и PDF, текст выступления.
3. Передайте Codex путь к этой папке и брифу. [AGENTS.md](AGENTS.md) определяет общие правила, [WORKFLOW.md](WORKFLOW.md) описывает весь процесс.
4. Попросите начать с анализа материалов и обновить документы планирования. Если нужен этап согласования, отметьте его в брифе.
5. Когда готовы исходники и утверждён подход, попросите собрать выбранный результат по маршруту [TECH_STACK.md](TECH_STACK.md). Для самостоятельной локальной сборки используйте команды ниже.

Примеры запросов:

> Прочитай AGENTS.md, BRIEF.md и материалы. Сверь обязательные требования и заполни OUTLINE.md. Данные без источника явно пометь.

> Изучи референсы визуально и заполни REFERENCE_ANALYSIS.md. Предложи палитру и единую сетку, подготовь storyboard.

> Собери титульный, информационный и аналитический пробные слайды. Экспортируй, покажи ошибки и спроси о согласовании, как указано в брифе.

> Обнови только слайд с ID results по новому CSV. Сохрани остальной дизайн, пересобери и сравни рендер до и после.

> Проверь финальные страницы по QUALITY_CHECKLIST.md, исправь исходники и повтори экспорт.

## Установка локальных инструментов

Нужны Node.js 22+ с npm, Python 3.10+ и Poppler. Для экспорта установите LibreOffice или используйте настольный PowerPoint на Windows. Выберите шрифты, доступные и в PowerPoint, и в среде рендера. [TECH_STACK.md](TECH_STACK.md) содержит официальные источники.

Windows PowerShell, из корня репозитория:

~~~powershell
Set-Location docs/presentations
npm.cmd ci
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Get-Command node,pdftoppm
~~~

Если у Poppler или LibreOffice другой путь, задайте `PDFTOPPM_PATH` или `SOFFICE_PATH` строкой с абсолютным именем исполняемого файла. При установленном PowerPoint можно явно выбрать `--engine powerpoint`. Когда нужны резервные шрифты, задайте переменные перед сборкой, например `$env:PRESENTATION_FONT_SANS = 'Arial'` и `$env:PRESENTATION_FONT_MONO = 'Consolas'`.

Linux, пример для Debian/Ubuntu при установленном актуальном Node.js:

~~~bash
cd docs/presentations
sudo apt install libreoffice-impress poppler-utils python3-venv
npm ci
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
~~~

Далее `python` означает Python с установленным Pillow. Подставьте путь к Python из .venv при отсутствии активированного окружения. На Windows используйте `npm.cmd`, если запуск `npm.ps1` ограничен.

## Сборка, изменение и проверка

Локальный [манифест](src/deck.mjs) задаёт порядок девяти слайдов. Отдельные модули находятся в `src/slides/`, общая тема — в [theme.mjs](src/styles/theme.mjs). Для изменения одного слайда редактируйте его модуль. Синхронизируйте заметки модуля с [текстом выступления](planning/SPEAKER_NOTES.md).

~~~js
// Схема модуля. Вставьте факты из утверждённого storyboard.
export default {
  id: 'example-id',
  assets: [],
  notes: [],
  render(slide, { pptx, theme, asset }) {
    // Добавьте отдельные редактируемые объекты с помощью src/components/.
  },
};
~~~

Команды для воспроизведения финального экспорта из `docs/presentations` в PowerShell с PowerPoint и Poppler:

~~~powershell
$env:PRESENTATION_FONT_SANS = 'Arial'
$env:PRESENTATION_FONT_MONO = 'Consolas'
npm run check:assets
npm run build -- --out output/FitnessGuysSolution.pptx
python scripts/validate_pptx.py output/FitnessGuysSolution.pptx
python scripts/media.py export output/FitnessGuysSolution.pptx --output output/FitnessGuysSolution.PDF --engine powerpoint
python scripts/media.py render output/FitnessGuysSolution.PDF --output previews/revision-1
python scripts/media.py contact previews/revision-1 --output previews/contact-1.png
~~~

Команда `npm run build -- --slide your-id --out previews/one-slide.pptx` собирает выбранный слайд для проверки. Опция `--slide` повторяема, порядок берётся из манифеста. Оставьте отдельный путь для прототипа. Для повторной полной сборки повторите команду `build` с тем же выходным файлом и создайте новую папку рендеров, например `previews/revision-2`. Сохраните прошлый рендер для проверки затронутых слайдов. Финальный вывод должен целиком пройти [чек-лист](QUALITY_CHECKLIST.md). Откройте контактную таблицу, затем просмотрите каждое PNG в полном размере. Для проверки отдельных команд доступны `node scripts/build.mjs --help` и `python scripts/media.py --help`.

## Продолжить в новой сессии Codex

Передайте открытый репозиторий, эту папку и актуальный бриф. В планировании сохраните источники, согласованные решения, стабильные ID слайдов и список открытых вопросов. Оставьте редактируемый исходник, выбранные шрифты и последнюю версию экспорта. Пример нового запроса:

> Продолжи из docs/presentations. Прочитай AGENTS.md, BRIEF.md и planning, проверь текущие источники и последнюю сборку. Правь только блок, указанный в storyboard. Дай команды для повторной сборки и отметь, что проверено.
