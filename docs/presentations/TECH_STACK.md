# Технический стек

## Маршрут Codex и локальная сборка

Для будущего запроса на создание или изменение презентации в Codex сначала проверьте активный Presentations Skill и следуйте его правилам назначения. В изученной версии новый deck по умолчанию направляется в Spaces, в том числе при запросе PowerPoint. При работе с существующим файлом, Google Slides или SharePoint применяются соответствующие условия skill. Artifact Tool — официальный путь для указанных в skill сценариев локального редактирования и экспорта. В среде Codex доступны Node.js, Python и пакет `@oai/artifact-tool` через workspace dependencies. При запросе на создание реальной презентации используйте актуальное руководство skill и проверяйте итоговые возможности выбранного редактора.

Самостоятельная CLI-сборка из исходников этого репозитория использует **одну** библиотеку PowerPoint, PptxGenJS. Это полезно для воспроизводимого локального результата, когда пользователь запускает скрипт сам или отдельно выбирает такую сборку. Один и тот же deck не нужно параллельно реализовывать двумя генераторами. Экспорт, рендер и проверка принимают PPTX также из официального редактора.

## Инструменты

| Инструмент | Установка и назначение | Ограничение и документация |
| --- | --- | --- |
| Node.js, npm, JavaScript ESM | Установите поддерживаемый Node.js не ниже 22. Выполните `npm ci` и `npm run build`. Модули `.mjs` позволяют обойтись без отдельной компиляции. | TypeScript пригодится при росте сложных компонентов. Здесь статические типы самого PptxGenJS доступны в редакторе, дополнительная сборка не нужна. [Node.js](https://nodejs.org/en/download). |
| PptxGenJS | Версия закреплена в [package.json](package.json). `addText`, `addShape`, `addImage`, `addChart`, `addTable` и `writeFile` собирают локальный редактируемый PPTX. | Сложная геометрия, переносы, прозрачность и шрифты требуют проверки конечным рендерером. [Основной API](https://github.com/gitbrent/PptxGenJS) · [Charts](https://gitbrent.github.io/PptxGenJS/docs/api-charts/) · [Images](https://gitbrent.github.io/PptxGenJS/docs/api-images/). |
| image-size | Устанавливается вместе с пакетами npm. Читает размеры локального изображения для сохранения пропорций. | Для SVG нужен читаемый `viewBox` или размеры. Для фотографий с ориентацией EXIF сначала нормализуйте поворот. [Документация проекта](https://codeberg.org/image-size/image-size). |
| Python и Pillow | Python 3.10+ для CLI и ZIP/XML-проверки. Установите Pillow из [requirements.txt](requirements.txt) для контактной таблицы. | Диагностика структуры и прямоугольников приближённая. Она проверяет связи и край слайда, но не текстовые переносы и состав сложных групп. [Python ZIP](https://docs.python.org/3/library/zipfile.html) · [Pillow ImageOps](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html). |
| LibreOffice Impress | Установите LibreOffice, добавьте `soffice` в PATH или задайте `SOFFICE_PATH`. Скрипт запускает `--headless --convert-to pdf:impress_pdf_Export` с отдельным профилем. | Экспорт может отличаться от PowerPoint в переносах, шрифтах и отдельных эффектах. [Параметры LibreOffice](https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html). |
| PowerPoint для Windows | При наличии настольного PowerPoint используйте `--engine powerpoint`. PowerShell открывает исходник доступным только для чтения и экспортирует PDF в указанную папку. | Требуется работающий настольный Office в сеансе Windows. В Linux используйте LibreOffice. [Presentations.Open](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.presentations.open) · [Presentation.SaveAs](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.presentation.saveas). |
| Poppler | Установите утилиты Poppler. Укажите `pdftoppm` в PATH или задайте `PDFTOPPM_PATH`. `media.py render` превращает все страницы PDF в PNG. | Растровая проверка зависит от PDF и доступных ему шрифтов. [Poppler](https://poppler.freedesktop.org/). |
| Matplotlib | При необходимости установите `python -m pip install matplotlib`. Готовьте научные диаграммы из сохранённых данных и экспортируйте SVG или PNG через `savefig`. | Статическая картинка в PPTX не даёт редактировать значения. Для обычного графика отдайте приоритет нативной диаграмме. [Matplotlib savefig](https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.savefig.html). |
| SVG и Mermaid | Создавайте оригинальные схемы. Для Mermaid по необходимости установите `@mermaid-js/mermaid-cli` и выполните `mmdc -i diagram.mmd -o diagram.svg`. Храните исходник схемы. | Проверьте текст и прозрачность SVG в целевом рендерере. Держите простые блоки, стрелки и подписи нативными. [SVG](https://www.w3.org/TR/SVG2/) · [Mermaid CLI](https://github.com/mermaid-js/mermaid-cli). |
| ImageGen | При доступности используйте встроенный инструмент Codex для иллюстраций, текстур и вырезанных объектов. Описание промпта в [ASSET_GUIDELINES.md](ASSET_GUIDELINES.md). | Права использования, фактические данные, надписи и реальные скриншоты требуют самостоятельной проверки. |

## Устройство исходников

- [Тема](src/styles/theme.mjs) хранит холст, поля, интервалы, цвета, шрифты и размеры. Настройки шрифтов можно переопределить через `PRESENTATION_FONT_SANS` и `PRESENTATION_FONT_MONO`.
- [Компоненты](src/components/elements.mjs) создают редактируемый текст, таблицы, графики и изображения с пропорциональным масштабом. Они принимают прямоугольник в дюймах и параметры темы.
- [Общие макеты](src/layouts/common.mjs) рассчитывают рабочую область и колонки. Специализированный слайд может использовать свою композицию из [библиотеки](SLIDE_LAYOUTS.md).
- [Манифест](src/deck.mjs) задаёт порядок. Держите один дескриптор на слайд с ID, массивом `assets`, функцией `render` и необязательными заметками. Ресурсы объявляются относительно папки `assets`. Это позволяет проверить их наличие раньше сборки.
- [Валидатор PPTX](scripts/validate_pptx.py) проверяет ZIP, XML, внутренние связи и прямоугольники верхнего уровня. Потенциальные пересечения по умолчанию являются предупреждениями. Для намеренно перекрывающейся декоративной подложки задайте `objectName: 'decor:…'`. Проверка границ применяется и к таким объектам. Группы диагностируются по внешней геометрии, поиск переполнения, проверки шрифтов и визуальных эффектов делайте по PNG.

## Платформы

Windows поддерживает экспорт через установленный PowerPoint или LibreOffice, Linux — через LibreOffice. Попплер и Python нужны для визуального контроля на обеих платформах. Команды и настройка PATH приведены в [README.md](README.md). При подготовке этого комплекта в Windows обнаружены Node 24 из runtime Codex, Python 3.14, Pillow, PowerPoint и Poppler. LibreOffice и Poppler не обнаружены в доступном Linux-окружении; полная Linux-сборка требует установки указанных инструментов.
