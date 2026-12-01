# Перераспределение самокатов

Техническое задание и промпты для команды из пяти человек. Прототип загружает сценарий benchmark v2, распределяет перевозки своим Greedy, строит пути через A*, исполняет план в симуляции и перестраивает путь при перекрытии. Оценщик v2 проверяет фактически пройденные дороги, а команда показывает этот процесс на защите.

Чтобы начать работу, откройте репозиторий в Codex, передайте этот файл и вставьте блок своей роли. Если работаете без клона, приложите **весь Markdown-файл** вместе с выбранным блоком. Контрольный вход и ожидаемый результат приведены ниже. Для полного прогона положите у себя общий архив v2 и укажите папку, где лежат `benchmark.py`, `manifest.json` и `cases/`. Учебные слайды и исходные правила полезны для защиты, а контракты для написания кода собраны здесь.

| Участник | Работа | Промпт |
| --- | --- | --- |
| 1 | Обработка входных данных, общие типы и экспорт решения | [Промпт 1](#промпт-1-входные-данные) |
| 2 | Граф дорог и поиск пути A* | [Промпт 2](#промпт-2-маршрутизатор) |
| 3 | Собственный Greedy для назначения рейсов | [Промпт 3](#промпт-3-greedy) |
| 4 | Симуляция и визуализация работы фургонов | [Промпт 4](#промпт-4-симуляция-и-визуализация) |
| 5 | Проверка результатов, сравнение и презентация | [Промпт 5](#промпт-5-прогоны-и-презентация) |

## Цель и критерии готовности

1. На вход подаётся один JSON из `cases/` benchmark v2. На выходе есть назначения фургонов, список остановок с действиями, дороги между остановками и время проезда. В итогах показываем `distance_km` и `makespan_minutes` — суммарный пробег и время завершения последнего фургона.
2. Фургоны стартуют в указанных узлах пустыми, в каждом помещается до 10 самокатов. После выполнения плана парковки достигают целевых запасов, груз в фургонах равен нулю, срок сценария соблюдён. Погрузка и разгрузка мгновенные. Возврат на базу и управление зарядкой для v2 не требуются.
3. Город задан направленными рёбрами. Время проезда берётся для периода сценария, километры считаются по длинам пройденных рёбер. При перекрытии движение по уже начатому ребру заканчивается. Перед следующим въездом симулятор ищет объезд через A* из текущего узла. Если пути нет, отображаем недоставленный груз и незавершённое задание.
4. Для таблицы полных решений на каждой выполненной остановке передаём `edge_ids`, в том числе пустой список при остановке в текущем узле. Успех подтверждает независимый оценщик v2 с `complete == true`. При сравнении сначала проверяем полноту, затем сравниваем пробег. При равном пробеге предпочитаем меньший `makespan_minutes`. На слайдах показываем обе величины.
5. Контрольный сценарий с перекрытием проходит сквозь симулятор и оценщик. На защите видно исходный путь, получение события, объезд и завершение перевозки. Для рабочего решения целимся в **1000 из 1000 полных сценариев** и сообщаем фактический итог прогона. Это критерий приёмки текущего корпуса, а не гарантия глобального оптимума или выполнимости любого нового ввода.

Основная сдаваемая версия — **свой Greedy + A***. У Greedy два правила выбора рейса, `distance` и `earliest`. Для обоих используем наш маршрутизатор и один оценщик. Для каждого сценария из проверенных полных планов выбираем план с меньшим пробегом и при равенстве с меньшим временем. Так, если `distance` оставил дефицит, можно вернуть полный план `earliest`. Tabu Search остаётся улучшением после рабочего сквозного прогона, если хватает времени.

В тестовом расчёте этих двух правил с маршрутизатором оценщика `distance` завершил 999 из 1000 сценариев, `earliest` — 1000 из 1000. Случай `hard_morning_s101` добавлен в короткий прогон для проверки запасного правила. Результаты команды с собственным A* определяет общий прогон.

## Архитектура и форматы

Проект на Python 3.10+ без внешних пакетов для расчёта и проверки. Визуализация может использовать стандартный `tkinter` с текстовым режимом на случай отсутствия Tk.

```text
scooter_rebalance/
  __init__.py          # участник 1
  models.py            # участник 1, общий контракт, первый коммит
  benchmark_io.py      # участник 1, вход и экспорт
  routing.py           # участник 2, A*
  greedy.py            # участник 3, распределение
  simulation.py        # участник 4, движение и реакция на события
  demo.py              # участник 4, карта и пошаговый запуск
  run_benchmarks.py    # участник 5, пакетный прогон и CSV
tests/                 # каждый ведёт тесты своей части в отдельных файлах
  fixtures/edge_closure_detour.json  # участник 1, вход из раздела ниже
docs/presentations/    # участник 5, материал доклада и итоговый PDF
```

Цепочка работы выглядит так. `load_case → AStarRouter → plan_greedy → simulate → to_benchmark_solution → evaluate`. Симулятор получает план перевозок и функцию поиска пути. Демонстрация управляет шагами того же симулятора. Оценщик используется на выходе как независимая проверка.

### Вход benchmark v2

| Поле JSON | Что прочитать и сохранить |
| --- | --- |
| `version`, `distance_model`, `day_type` | Значения `2`, `weighted_graph`, `weekday`. |
| `id`, `difficulty`, `period`, `deadline_minutes` | ID сценария, уровень, период и срок от начала симуляции. Ключи периодов `morning`, `daytime`, `evening`, `night`. |
| `nodes[]` | `id` и необязательные `x_km`, `y_km`. Узел может быть перекрёстком без парковки. |
| `edges[]` | `id`, `from`, `to`, `distance_km`, `travel_minutes` со значением по каждому периоду. У каждого направления свой ID. |
| `stations[]` | `id`, `node_id`, `available`, `target`. Для остановок используем ID парковки, для поиска пути — ID узла. |
| `trucks[]` | `id`, `start_node_id`, `capacity`, `initial_load`. |
| `events[]` | `at_minute`, `edge_ids`. Закрытие действует до конца сценария и запрещает новые въезды на указанные рёбра. |

В v2 всего от 150 до 200 самокатов, сумма целевых запасов равна исходному запасу. Фургонов от двух до пяти. Максимальные сроки периодов в минутах — 180, 420, 300 и 540 соответственно. Используем значение `deadline_minutes` конкретного входа. Сохраняем полную точность минут и километров. Для сравнения времён на границе используем `EPS = 1e-9` из `models.py`.

### Типы и интерфейсы Python

Имена полей и порядок аргументов ниже — общий контракт. Записи в `models.py` можно оформить как `dataclass(frozen=True)`. Справочники в `Case` читаются по ID. Изменяемый запас и состояние машин хранятся в симуляторе отдельно.

```text
Node(id: str, x_km: float | None = None, y_km: float | None = None)
Edge(id: str, from_node: str, to_node: str, distance_km: float,
     travel_minutes: dict[str, float])
Station(id: str, node_id: str, available: int, target: int)
Truck(id: str, start_node_id: str, capacity: int, initial_load: int)
ClosureEvent(at_minute: float, edge_ids: tuple[str, ...])
Case(id: str, difficulty: str, period: str, deadline_minutes: float,
     nodes: dict[str, Node], edges: dict[str, Edge], stations: dict[str, Station],
     trucks: dict[str, Truck], events: tuple[ClosureEvent, ...])

Trip(pickup_station_id: str, drop_station_id: str, count: int)
Plan = dict[str, tuple[Trip, ...]]  # ID фургона -> рейсы в порядке выполнения

PathResult(edge_ids: tuple[str, ...], minutes: float, distance_km: float)
PathFinder = Callable[[str, str, frozenset[str]], PathResult | None]

Traversal(edge_id: str, depart_minute: float, arrive_minute: float)
Visit(station_id: str, at_minute: float, pickup: int, drop: int,
      load_after: int, edge_ids: tuple[str, ...])
Reroute(at_minute: float, node_id: str, station_id: str,
        old_edge_ids: tuple[str, ...], new_edge_ids: tuple[str, ...] | None)
TruckTrace(truck_id: str, traversals: tuple[Traversal, ...], visits: tuple[Visit, ...],
           reroutes: tuple[Reroute, ...], finish_minute: float, load: int,
           pending_stops: int)
SimulationResult(traces: dict[str, TruckTrace], final_stock: dict[str, int],
                 complete: bool, unmet_target: int, distance_km: float,
                 makespan_minutes: float, errors: tuple[str, ...])
```

| Модуль | Функция для соседних модулей |
| --- | --- |
| `benchmark_io.py` | `load_case(path: str \| Path) -> Case`, `parse_case(raw: dict) -> Case`, `to_benchmark_solution(result: SimulationResult) -> dict` |
| `routing.py` | `AStarRouter(case: Case)` и `router.find_path(start_node_id, goal_node_id, closed_edge_ids) -> PathResult \| None`. В код планирования и симуляции передаём `router.find_path`. |
| `greedy.py` | `plan_greedy(case: Case, find_path: PathFinder, *, strategy: str = "distance") -> Plan` |
| `simulation.py` | `simulate(case: Case, plan: Plan, find_path: PathFinder) -> SimulationResult`, а для пошагового режима `Simulator(case, plan, find_path)` с `snapshot()`, `step()`, свойством `done` и `result()`. |

Каждый `Trip` разворачивается в две остановки. Сначала забираем `count` на парковке отправления, затем выгружаем столько же на парковке назначения. К каждой остановке ведёт один участок, который может содержать много рёбер. В `Visit.edge_ids` записывается фактический путь **от предыдущей остановки или стартового узла до этой остановки**, включая все пройденные части до и после объезда. У каждой машины свой список выполненных остановок.

## Участник 1 Обработка входных данных

Первый небольшой коммит содержит `models.py` и `__init__.py` с общими типами из таблицы. Это позволит остальным писать без заглушек интерфейсов. Затем реализуйте независимый загрузчик и сериализатор.

1. `load_case` открывает файл как UTF-8 с поддержкой BOM, читает JSON и передаёт объект `parse_case`. Ошибки формата должны называть проблемное поле или ID. Необязательные координаты можно оставить `None`.
2. `parse_case` проверяет версию, период, допустимый срок, уникальные непустые строковые ID, ссылки дорог и парковок на узлы, ссылки событий на дороги. Длины и времена проезда должны быть положительными конечными числами, а в `travel_minutes` должны быть все четыре периода. Остатки и цели — целыми неотрицательными числами. Проверьте сумму запасов и целей, вместимость, пустой старт и интервал событий `0 < at_minute < deadline_minutes`. Событие содержит непустой список уникальных ID рёбер. Отсортируйте события по времени. Сохраните все значения времени без округления.
3. `to_benchmark_solution` принимает **полный** `SimulationResult`. Для неполного поднимайте понятный `ValueError`. Для каждого фургона с посещениями сформируйте `{"truck_id": id, "stops": [...]}`. В остановку запишите `station_id`, `pickup`, `drop`, `edge_ids` как список. Для `edge_ids` берите `Visit.edge_ids`. В корне JSON есть только `routes`. Маршруты сортируйте по ID фургона, порядок его посещений сохраняйте.

```text
parse_case(raw):
  verify header and deadline
  index and validate nodes/edges/stations/trucks by id
  check stock totals, vehicle limits and event references
  return Case(..., events=tuple(sorted(events by minute)))

to_benchmark_solution(result):
  if not result.complete: raise ValueError
  for trace in traces in truck ID order:
    for visit in trace.visits in simulation order:
      emit station_id, pickup, drop, edge_ids=list(visit.edge_ids)
  return {"routes": routes with at least one stop}
```

Проверки роли включают загрузку контрольного входа, неверный `node_id` или ID ребра, присутствие `edge_ids: []` на начальной погрузке и отказ экспорта для неполного прогона. Участник 1 также добавляет приведённый ниже контрольный JSON-файл в `tests/fixtures/`.

## Участник 2 Поиск пути A*

Постройте для одного `Case` ориентированные списки исходящих рёбер. В A* сравниваем путь сначала по времени, затем по километрам при равном времени. На каждом ребре время берём из `edge.travel_minutes[case.period]`. Закрытые ID исключаются из переходов. Переданный набор перекрытий отражает знания на текущий момент. Будущие события получает симулятор, поэтому `find_path` о них не спрашивает.

Для эвристики используйте прямое расстояние в координатах узлов. Если у всех узлов есть координаты, найдите `alpha = min(время ребра / прямая длина ребра)` по рёбрам с положительной прямой длиной. Тогда `h(node) = alpha * прямая длина от node до цели`. Это нижняя оценка времени по неравенству треугольника. Если координат нет или коэффициент нельзя вычислить, используйте `h = 0`. Километры на пути всегда суммируйте по настоящим рёбрам. Для скорости можно запоминать ответы по `(start_node_id, goal_node_id, closed_edge_ids)` внутри одного экземпляра роутера.

```text
find_path(start, goal, closed):
  if start == goal: return PathResult((), 0.0, 0.0)
  best[start] = (0.0, 0.0)                   # минуты, километры
  parent = {}                               # узел -> ребро входа
  heap.push((h(start), 0.0, 0.0, start))     # f, g_km, g_minutes, node
  while heap not empty:
    _, km, minutes, node = heap.pop_min()
    if best[node] != (minutes, km): continue
    if node == goal:
      return result reconstructed through parent edges
    for edge in outgoing[node] sorted by edge id:
      if edge.id in closed: continue
      candidate = (minutes + period_time(edge), km + edge.distance_km)
      if candidate improves best[edge.to_node]:
        store candidate and edge in best and parent
        push (candidate.minutes + h(edge.to_node), candidate.km,
              candidate.minutes, edge.to_node)
  return None
```

Обращение к неизвестному узлу считайте ошибкой ввода. `None` означает, что известные узлы сейчас не связаны допустимым путём. Для контрольного входа утром из A в D получаем `A_X, X_D`, 4 мин и 2 км. Из X в D после закрытия `X_D` и `D_X` получаем `X_C, C_D`, 6 мин и 2,4 км. Вечером A* должен выбрать объезд из A уже по весам периода. Проверьте также изолированный узел и `start == goal`.

## Участник 3 Собственный Greedy

Решайте, какой фургон и сколько самокатов перевозит. Разрешены многократные рейсы и посещения парковок. В рамках одного рейса груз забирается из одной парковки и полностью доставляется в другую. Опора на исходный избыток и исходный дефицит делает каждую назначенную партию независимой от того, успело ли приехать другое транспортное средство.

Для каждой парковки вычислите `balance = available - target`. Запомните прогнозируемый узел и время освобождения каждого фургона, начиная с его стартового узла и нулевой минуты. Пока есть дефицит, ищите лучший следующий рейс среди троек «источник, получатель, фургон». Считайте оба участка пути — подъезд пустого фургона и везущий груз участок. Оценивайте на начальном графе с `frozenset()` закрытий. Проверка реальных сроков и перекрытий происходит в симуляции.

```text
plan_greedy(case, find_path, strategy):
  balance = available - target for each station
  position[truck] = start node
  free_at[truck] = 0.0
  trips[truck] = []
  repeat:
    best = None
    for src where balance[src] > 0:
      for dst where balance[dst] < 0:
        loaded = find_path(src.node, dst.node, empty_closed)
        if loaded is None: continue
        for truck in trucks:
          approach = find_path(position[truck], src.node, empty_closed)
          if approach is None: continue
          q = min(balance[src], -balance[dst], truck.capacity)
          finish = free_at[truck] + approach.minutes + loaded.minutes
          if finish > deadline_minutes + EPS: continue
          km_per_scooter = (approach.distance_km + loaded.distance_km) / q
          if strategy == 'distance': key = (km_per_scooter, finish, truck.id, src.id, dst.id)
          if strategy == 'earliest': key = (finish, km_per_scooter, truck.id, src.id, dst.id)
          keep candidate with smallest key
    if no candidate: stop
    append Trip(src.id, dst.id, q) to trips[truck]
    balance[src] -= q
    balance[dst] += q
    position[truck], free_at[truck] = dst.node, finish
  return map of truck id to tuple of trips for used trucks
```

`distance` расставляет приоритеты по пробегу на доставленный самокат. `earliest` позволяет сравнить, что даёт приоритет ранней доставки, и служит запасным правилом при проверке корпуса. Оба правила пишем самостоятельно. Они используют один API A*. Если нет допустимого рейса, возвращаем найденный план. Планировщик меняет прогнозный баланс, а фактический запас меняет симулятор при выполнении остановок. `Case` остаётся общим входом. Если понадобится ускорение, переиспользуйте кэш маршрутизатора и вычисляйте путь с грузом один раз на пару.

Проверьте пустой план при полном балансе, разбивку 20 самокатов на рейсы не более 10, учёт подъезда, пропуск недостижимого места и равные результаты при повторном запуске. Для своих тестов можно передать `find_path` с маленькой заданной матрицей путей.

Если базовая версия уже проходит проверку и остаётся время, в отдельном `tabu.py` можно добавить улучшение. Начните с полного плана Greedy. Соседи меняют очередность двух целых рейсов у одной машины или переставляют целый рейс между машинами. Каждый кандидат прогоните через симулятор, рассматривайте только `complete` и сохраняйте лучший по `(distance_km, makespan_minutes)`. Память Tabu на несколько итераций запрещает обратный ход. Разрешайте его, если он улучшает лучший план за весь поиск. Для пробы ограничьтесь 15 итерациями и 12 кандидатами на итерацию. Начальный план участвует в выборе результата, поэтому улучшение можно отключить в любой момент.

## Участник 4 Симуляция и визуализация

Реализуйте одну модель движения для пакетного прогона и карты. Держите общие остатки парковок, время и груз каждого фургона, текущий узел или ребро, номер следующей остановки, оставшийся путь до неё, протокол пройденных рёбер, посещений и объездов. `Simulator.snapshot()` возвращает текущее состояние для отрисовки. `step()` обрабатывает один момент виртуального времени, возвращает снимок после него или `None`, когда работа закончена. В снимке нужны `minute`, остатки парковок, закрытые дороги и для каждого фургона узел или активное ребро, груз и оставшийся путь. `result()` возвращает итог после `done`. Обычная функция `simulate` вызывает `step()` до `done`.

Используйте очередь событий, чтобы фургоны ехали параллельно. Время следующего шага — минимум между ближайшим запланированным перекрытием и моментом, когда машина может начать или продолжить движение. При одинаковом времени применяйте перекрытия перед новыми въездами. Фургоны, готовые в один момент, обрабатывайте по ID, как оценщик. Пока фургон едет, груз и уже выбранное ребро сохраняются до прибытия. Перед въездом проверяйте, успеет ли он завершить участок к дедлайну.

```text
initialize stock and vehicles from Case
expand each Trip to a pickup and a drop stop
enqueue all active trucks at time 0 and keep closure events in time order

step():
  t = next arrival or closure time
  reveal closures at t before new edge entries
  for each truck ready at t, sorted by id:
    if arriving on an edge: update node to the edge destination
    while a next stop exists:
      if already at stop node:
        check drop <= load and pickup <= stock + drop
        check 0 <= load - drop + pickup <= capacity
        once all checks pass, apply drop then pickup
        record Visit with all actual edge IDs since previous stop
        reset the leg log and advance to next stop
        continue
      if new leg or saved suffix intersects the closed edge set:
        query A* from current node to stop with the known closures
        if an active leg lost its original suffix: record the old and new paths
        if no route: mark this truck stalled and retain cargo; break
      take the first edge of the remaining path
      assert edge is connected and open
      if t + period_time(edge) > deadline + EPS: mark stalled; break
      record Traversal(edge_id, t, arrival); append edge to leg log
      enqueue arrival and keep the truck in transit until then; break
    when all its stops are completed, record finish time
  return a snapshot for the demo
```

`complete` означает, что дефицит равен нулю, нет ошибок и невыполненных остановок, все фургоны пусты и срок соблюдён. `distance_km` суммирует длины `Traversal` всех машин. `makespan_minutes` равен максимальному времени окончания фургона. Храните время и ID пройденных дорог в порядке фактического исполнения. Для закрытия в пути сохраните в журнале минуту получения события и минуту объезда, если они различаются. Счётчик объездов для защиты берите из нашего журнала `TruckTrace.reroutes`. При явных `edge_ids` оценщику уже подан готовый фактический путь, поэтому его `reroute_count` может быть нулём.

`demo.py` показывает карту узлов и парковок, легенду фургонов, время, груз, открытые и перекрытые дороги и подсвечивает оставшийся путь. Для каждого фургона показывайте маршрутный лист с остановками, действиями и временем посещений из трассы. Если координат нет, раскладывайте узлы детерминированно по окружности. Хватит кнопок «Начать заново» и «Следующий шаг». Перекрытие в контрольном примере поступает на минуте 1 как запланированное событие во время пошагового прогона. Если Tk недоступен, `--text` печатает те же шаги, изменения маршрутов и итоговые метрики. Флаг `--reference-plan` фиксирует два контрольных рейса для `edge_closure_detour`. Обычный запуск строит план Greedy, правило задаётся `--strategy distance` или `--strategy earliest`, по умолчанию `distance`.

```bash
python -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --reference-plan
python -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --reference-plan --text
```

Проверьте перекрытие до въезда, момент въезда, закрытие уже начатого ребра, отсутствие пути и параллельность фургонов. Для проверки склада используйте начальные остатки из входа и убеждайтесь, что самокаты на парковках и в кузовах сохраняются.

## Участник 5 Прогоны и презентация

Сделайте `run_benchmarks.py`. Принимайте `--benchmark-dir`, `--output`, повторяемый `--case-id` для короткого прогона и необязательный `--solutions-dir`. Без фильтра проходите `cases` из `manifest.json` в указанном порядке. Значения ID ищите в манифесте. Если указанный ID отсутствует, сообщите об ошибке. Загружайте исходный JSON неизменным, а для нашей программы создавайте `Case` через `parse_case`. Официальный `evaluate(raw_case, solution)` можно один раз импортировать из указанного `benchmark.py` через `importlib.util`, чтобы не запускать отдельный процесс на каждую строку. В ручной проверке допустим официальный CLI `python PATH_TO_BENCHMARK_V2/benchmark.py evaluate CASE.json SOLUTION.json`.

```text
for case entry in the manifest or requested case IDs:
  read raw case and build Case
  for strategy in ('distance', 'earliest'):
    start a computation timer
    create AStarRouter(case)
    plan = plan_greedy(case, router.find_path, strategy=strategy)
    run = simulate(case, plan, router.find_path)
    if run incomplete: record 'incomplete', unmet_target and explanation
    otherwise:
      solution = to_benchmark_solution(run)
      assert every stop contains edge_ids
      checked = official_evaluate(raw_case, solution)
      compare official and simulated minutes, distance and completeness
      record 'ok' only for complete and matching results
      optionally write solution JSON using case ID and strategy in the filename
    on an error, record 'error' and continue
    record elapsed computation time
  select the best 'ok' row by (distance_km, makespan_minutes), prefer distance on full tie
  write a 'selected' row with the metrics and source method of that validated solution
  if there is no 'ok' row: mark 'selected' incomplete or error and explain both failures
```

Используйте CSV со столбцами `case_id`, `difficulty`, `period`, `method`, `selected_from`, `status`, `complete`, `unmet_target`, `distance_km`, `makespan_minutes`, `reroute_count`, `runtime_ms`, `error`. `reroute_count` здесь из нашего симулятора. Несовпадение метрик или ошибка оценщика получают статус `error`, неполный прогон — `incomplete`. Для сравнения метрик симулятора и оценщика допускайте погрешность `1e-9`. Для строки `selected` поле `selected_from` содержит имя выбранного правила, а `runtime_ms` — суммарное вычислительное время двух прогонов. Если передана папка решений, сохраняйте и выбранный JSON под суффиксом `.selected.json`. Завершайте CLI с ненулевым кодом, если для какого-то сценария нет полного проверенного `selected` или у кандидата возникла ошибка. Неполный кандидат при полном втором решении остаётся отдельной диагностической строкой. CSV сохраняется и при ненулевом коде. Округление применяйте при выводе в презентации.

```bash
python -m scooter_rebalance.run_benchmarks --benchmark-dir PATH_TO_BENCHMARK_V2 --output results/smoke.csv --case-id edge_closure_detour --case-id easy_daytime_s11 --case-id medium_daytime_s11 --case-id hard_daytime_s11 --case-id hard_morning_s101
python -m scooter_rebalance.run_benchmarks --benchmark-dir PATH_TO_BENCHMARK_V2 --output results/v2.csv
```

Показывайте по уровням easy, medium и hard число полных решений из всех случаев и обе метрики. Для сравнения километров и минут двух методов берите одинаковые сценарии, полные у обоих. Укажите число таких пар, отдельно покажите долю полных решений `selected` и сколько раз пригодилось запасное правило. Контрольные случаи можно вынести в короткую строку отдельно. Результаты готового Greedy из архива получены с маршрутизатором оценщика. Если используете их как ориентир, явно подпишите режим. Основная таблица команды сравнивает два собственных правила Greedy с одним A* и явными путями. Если добавили Tabu Search, покажите сравнение выбранного Greedy до и после Tabu тем же способом.

На слайдах нужны постановка задачи, обязанности и вклад всех пятерых, объяснение Greedy и A*, результаты benchmark, плюсы и минусы, future work, ссылка на [репозиторий GitHub](https://github.com/FitnessGuysSolution/fitness_guys_solution) и указание дополнительной функциональности других команд, если её использовали. Соберите `TeamName.PDF`, используйте фактические имена, вклад и измерения. В черновике допускаются подписанные места для результатов до общего прогона. По слайдам курса один участник загружает PDF в Moodle до 08:50 3 декабря 2026 года. Защита длится до 10 минут, затем 5 минут вопросов. На показ перекрытия выделите 3–4 минуты из этих десяти. Каждый участник готовит объяснение своей части.

Храните редактируемый материал и итоговый PDF в `docs/presentations/`. При оформлении используйте [гайд по визуальному стилю](docs/presentations/README.md) и связанный в нём PDF-референс. Для таблицы и схем особенно важны читаемые подписи, контраст и единые поля на холсте 16:9.

| Слайд или часть показа | Что показать | Кто говорит |
| --- | --- | --- |
| Задача и команда | Цель перевозок, ссылки и обязанности пяти участников | 5 |
| Сценарий v2 | Граф, старт фургонов, текущий и целевой запас | 1 |
| Назначение рейсов | Одна итерация Greedy с числовым примером и два правила выбора | 3 |
| Путь по дорогам | Как A* учитывает время, выбранный период и закрытые направления | 2 |
| Живая демонстрация | Два рейса, событие на минуте 1, объезд, груз и итоговые метрики | 4 |
| Результаты | Полнота, километры и минуты по уровням, режим явных путей | 5 |
| Плюсы, минусы и развитие | Воспроизводимость, ограничения жадного выбора и следующие шаги | 5 |

## Контрольный сценарий

Ниже содержимое `cases/edge_closure_detour.json` из benchmark v2 в компактной записи. Его можно сохранить в `tests/fixtures/edge_closure_detour.json`, чтобы писать и проверять код до получения полного архива. Для прогона всех 1000 сценариев используйте файлы оригинального корпуса из `manifest.json`.

```json
{
  "version": 2,
  "id": "edge_closure_detour",
  "difficulty": "edge",
  "period": "morning",
  "day_type": "weekday",
  "deadline_minutes": 180,
  "synthetic": true,
  "distance_model": "weighted_graph",
  "nodes": [{"id":"A"},{"id":"B"},{"id":"C"},{"id":"D"},{"id":"X"}],
  "edges": [
    {"id":"A_X","from":"A","to":"X","distance_km":1,"travel_minutes":{"morning":2,"daytime":2,"evening":2,"night":2}},
    {"id":"X_A","from":"X","to":"A","distance_km":1,"travel_minutes":{"morning":2,"daytime":2,"evening":2,"night":2}},
    {"id":"X_D","from":"X","to":"D","distance_km":1,"travel_minutes":{"morning":2,"daytime":2,"evening":10,"night":2}},
    {"id":"D_X","from":"D","to":"X","distance_km":1,"travel_minutes":{"morning":2,"daytime":2,"evening":2,"night":2}},
    {"id":"X_C","from":"X","to":"C","distance_km":1.2,"travel_minutes":{"morning":3,"daytime":3,"evening":3,"night":3}},
    {"id":"C_X","from":"C","to":"X","distance_km":1.2,"travel_minutes":{"morning":3,"daytime":3,"evening":3,"night":3}},
    {"id":"C_D","from":"C","to":"D","distance_km":1.2,"travel_minutes":{"morning":3,"daytime":3,"evening":3,"night":3}},
    {"id":"D_C","from":"D","to":"C","distance_km":1.2,"travel_minutes":{"morning":3,"daytime":3,"evening":3,"night":3}},
    {"id":"B_D","from":"B","to":"D","distance_km":1.5,"travel_minutes":{"morning":3,"daytime":3,"evening":3,"night":3}},
    {"id":"D_B","from":"D","to":"B","distance_km":1.5,"travel_minutes":{"morning":3,"daytime":3,"evening":3,"night":3}}
  ],
  "stations": [
    {"id":"a","node_id":"A","available":6,"target":0},
    {"id":"b","node_id":"B","available":6,"target":0},
    {"id":"d","node_id":"D","available":138,"target":150}
  ],
  "trucks": [
    {"id":"v0","start_node_id":"A","capacity":10,"initial_load":0},
    {"id":"v1","start_node_id":"B","capacity":10,"initial_load":0}
  ],
  "events": [{"at_minute":1,"edge_ids":["X_D","D_X"]}]
}
```

Для проверки симулятора возьмите фиксированный `Plan` с `v0: Trip("a", "d", 6)` и `v1: Trip("b", "d", 6)`. Оба начинают с погрузки в своём узле. На минуте 1 закрываются `X_D` и `D_X`. Фургон `v0` прибывает в X на минуте 2, сохраняя груз, затем едет через C. Фургон `v1` прибывает в D на минуте 3, `v0` — на минуте 8. Ожидается `complete = true`, `unmet_target = 0`, `distance_km = 4.9`, `makespan_minutes = 8.0`. В нашей истории ожидается один пересчёт из X. Проверка этого примера оценивает симуляцию и экспорт. Отдельный запуск с `plan_greedy` проверяет распределение рейсов.

```json
{
  "routes": [
    {"truck_id":"v0","stops":[
      {"station_id":"a","pickup":6,"drop":0,"edge_ids":[]},
      {"station_id":"d","pickup":0,"drop":6,"edge_ids":["A_X","X_C","C_D"]}
    ]},
    {"truck_id":"v1","stops":[
      {"station_id":"b","pickup":6,"drop":0,"edge_ids":[]},
      {"station_id":"d","pickup":0,"drop":6,"edge_ids":["B_D"]}
    ]}
  ]
}
```

## Интеграция и порядок работы

Каждый участник работает в своей ветке и открывает Pull Request со своей частью. Первые 20 минут — общий контракт в `models.py` и контрольный вход, после которых остальная разработка идёт параллельно. Для тестов используйте `python -m unittest discover -s tests -v`. Greedy, симуляцию и экспорт можно тестировать на малых объектах и функциях-заглушках с согласованным контрактом, пока соседний PR собирается.

1. **Первый сквозной запуск.** Подключите загрузчик, фиксированные рейсы, A*, симуляцию, экспорт и оценщик. Добейтесь 4,9 км и 8 минут на контрольном примере.
2. **Первый рабочий алгоритм.** Подключите собственный Greedy. Запустите короткий набор easy, medium и hard, затем весь корпус. Исправляйте ошибки валидности и случаи, где оба правила оставили неполный план, до работы над улучшениями. Для демонстрации Greedy выберите правило, которое прошло тест на показываемом сценарии, и назовите его.
3. **Защита.** Зафиксируйте рабочую версию карты и команды запуска. Последний час оставьте на полный прогон, перенос фактических цифр в PDF и репетицию. На репетиции каждый объясняет свою часть и проверяет, что демонстрация воспроизводится.

## Промпты для Codex

Каждый блок — самостоятельная постановка задачи при приложенном файле. Передавайте Codex этот документ и только промпт своей роли. Если соседний модуль ещё не появился, используйте в тесте минимальные данные или функцию с согласованной сигнатурой. После объединения Pull Request запустите общий сценарий.

### Промпт 1 Входные данные

```text
Я участник 1 проекта FitnessGuysSolution/fitness_guys_solution. Реализуй мою часть в открытом клоне репозитория. Сначала прочитай IMPLEMENTATION_PLAN.md, особенно разделы «Архитектура и форматы», «Участник 1 Обработка входных данных» и «Контрольный сценарий». Это договорённость с четырьмя участниками, поэтому сохрани указанные имена типов, полей и функций.

Создай scooter_rebalance/__init__.py, models.py и benchmark_io.py. Сначала запиши общие dataclass и типы Plan и PathFinder в models.py, чтобы команда могла взять этот файл первым коммитом. Реализуй load_case(path), parse_case(raw) и to_benchmark_solution(result). Разбирай JSON v2 с UTF-8 BOM или без него, проверяй схему и ссылки, различай ID парковок и узлов. Сохраняй направленные рёбра, времена по периодам и порядок событий. Входные справочники не меняются при работе алгоритмов.

Экспортируй только полный SimulationResult. На каждое посещение запиши station_id, pickup, drop и edge_ids из фактической трассы, даже если список рёбер пуст. Добавь tests/fixtures/edge_closure_detour.json из документа и тесты роли. Проверь загрузку примера, понятную ошибку при неизвестном узле или дороге, экспорт пустого edge_ids и отказ при неполном результате. Сохрани исходный архив v2 как внешний вход.

Твои файлы — models.py, benchmark_io.py, __init__.py, контрольный fixture и тесты входа и экспорта. Запусти доступные тесты, перечисли изменённые пути и передай участникам точные сигнатуры. Общие структуры зафиксируй до работы над дополнительными проверками.
```

### Промпт 2 Маршрутизатор

```text
Я участник 2 проекта FitnessGuysSolution/fitness_guys_solution. Напиши A* в scooter_rebalance/routing.py в этом клоне. Прочитай IMPLEMENTATION_PLAN.md, разделы «Типы и интерфейсы Python» и «Участник 2 Поиск пути A*». Сохрани AStarRouter(case) и метод find_path(start_node_id, goal_node_id, closed_edge_ids), который возвращает PathResult с tuple ID рёбер, минутами и километрами либо None для недостижимой цели. Greedy и симулятор будут передавать этот метод как PathFinder.

Построй направленную смежность, считай основной вес по travel_minutes[case.period], при равном времени выбирай меньший пробег. Используй heapq, лучшие пары затрат и родительские рёбра. Вычисли безопасную эвристику из коэффициента alpha по формулам документа или используй h=0 при отсутствии пригодных координат. Пропускай все ID из переданного frozenset закрытий. Возвращай нулевой результат для одинаковых известных узлов. Кэш допустим для одного сценария при условии, что набор закрытий входит в ключ. События раскрывает симулятор. Этот модуль в них не заглядывает.

Добавь тесты для пути A → X → D утром, обхода X → C → D после закрытия, изменения выбора вечером, недостижимого и нулевого пути. Сравни минуты и километры с числами в документе. Если общий fixture ещё не добавлен, собери маленький граф в тесте на согласованных моделях. Меняй routing.py и тесты маршрутизации. Сообщи команды запуска и результаты, чтобы соседние участники могли подключить find_path.
```

### Промпт 3 Greedy

```text
Я участник 3 проекта FitnessGuysSolution/fitness_guys_solution. Реализуй собственное жадное распределение в scooter_rebalance/greedy.py. Прочитай IMPLEMENTATION_PLAN.md, разделы «Типы и интерфейсы Python» и «Участник 3 Собственный Greedy». Сохрани plan_greedy(case, find_path, *, strategy="distance") -> Plan. Вход Case не меняй. Рейс Trip содержит ID исходной и целевой парковок и count, весь груз одного рейса разгружается в одном месте.

Вычисли balance=available-target. На каждом шаге перебери парковки с избытком и дефицитом и доступные фургоны. Через переданный find_path оцени оба участка от текущей прогнозируемой позиции к погрузке и с грузом к выгрузке. На этапе оценки передавай пустой набор перекрытий. q = min(избыток, дефицит, вместимость). Исключай кандидатов без пути или с прогнозом позже дедлайна. Для distance используй ключ (дополнительные км/q, время завершения, truck_id, source_id, destination_id), для earliest поменяй первые два элемента местами. Добавь выбранный Trip нужному фургону, обнови прогнозируемую позицию, время и balance, повторяй до исчерпания допустимых кандидатов. Возвращай кортежи рейсов по ID используемого фургона. Фактические дороги добавит симулятор.

Не используй готовую функцию greedy из benchmark в реализации. Напиши тесты на маленьких данных с подставным find_path. Проверь баланс без рейсов, разбивку партии больше 10, учёт подъезда от позиции фургона, различие правил выбора, дедлайн и детерминизм. Меняй greedy.py и тесты распределения. Tabu Search добавляй только после сквозного рабочего прогона и при наличии времени по инструкции в документе. В отчёте дай краткое объяснение эвристики и фактические результаты проверок.
```

### Промпт 4 Симуляция и визуализация

```text
Я участник 4 проекта FitnessGuysSolution/fitness_guys_solution. Напиши scooter_rebalance/simulation.py и demo.py. Прочитай IMPLEMENTATION_PLAN.md, в особенности «Типы и интерфейсы Python», «Участник 4 Симуляция и визуализация» и «Контрольный сценарий». Реализуй simulate(case, plan, find_path) и пошаговый Simulator с snapshot(), step(), done и result(). Пакетный прогон и показ должны использовать одну модель движения.

Разверни Trip в pickup и drop. Держи общий запас парковок и отдельное состояние каждого фургона. Очередь событий обрабатывает параллельные прибытия и перекрытия, на той же минуте событие применяется перед новым въездом. Уже начатый участок надо доехать, а затем проверять оставшийся путь и при необходимости вызвать наш A* из текущего узла. Сохраняй груз и выполненные действия. Считывай событие только когда время симуляции до него дошло. При отсутствии пути или выходе за срок оставляй невыполненные остановки и отмечай неполный итог.

Пиши Traversal, Visit и Reroute по контракту. В Visit.edge_ids должен быть весь фактический путь к этой остановке, а у погрузки в стартовом узле этот список пуст. Суммируй километры и возьми максимальное время фургона. Добавь простую карту Tk с шагами и текстовый режим --text для той же машины состояний. Реализуй --case, --strategy и --reference-plan, чтобы показать рабочий Greedy или два рейса из контрольного примера. На экране нужны груз, появление закрытой дороги и новый путь. Для контроля ожидаются A → X → C → D, одна запись об объезде, 4.9 км, 8 минут и complete=true.

Веди simulation.py, demo.py и тесты своей части. Проверь обычный рейс, закрытие перед въездом и во время проезда, отсутствие пути и контрольный параллельный сценарий. Если Greedy или A* ещё не слиты, тестируй на фиксированном Plan и подставном PathFinder. Оставь точную команду показа и результаты тестов.
```

### Промпт 5 Прогоны и презентация

```text
Я участник 5 проекта FitnessGuysSolution/fitness_guys_solution. Сделай пакетную проверку и материалы защиты. Прочитай IMPLEMENTATION_PLAN.md, разделы «Цель и критерии готовности», «Участник 5 Прогоны и презентация» и «Контрольный сценарий». Соблюдай указанные CLI и CSV-формат.

Создай scooter_rebalance/run_benchmarks.py с --benchmark-dir, --output, повторяемым --case-id и необязательным --solutions-dir. Загружай manifest.json из распакованного v2. Для каждого выбранного сценария прогони distance и earliest с одинаковым A* и симулятором. Для полных результатов экспортируй edge_ids на каждой остановке, проверяй официальным evaluate на исходном JSON и сверяй километры, время и полноту. При неполноте или ошибке добавляй диагностическую строку и продолжай следующий прогон. Запиши строку selected с лучшим полным решением и правилом, которое его дало. Убедись, что неполный distance не мешает вернуть проверенный earliest. CSV сохраняй и при ненулевом коде. Команду короткого запуска возьми из документа. После интеграции выполни короткий и полный прогоны, проверь число случаев по манифесту и собери таблицу easy/medium/hard с долей полных решений, пробегом и временем.

Подготовь в docs/presentations/ план доклада и редактируемый материал с ролями, алгоритмами Greedy и A*, benchmark, плюсами и минусами, дальнейшими шагами, ссылкой на GitHub и сценарием живого показа. Прочитай docs/presentations/README.md, посмотри указанный там PDF-референс и оформи слайды по гайду. Собери TeamName.PDF, когда известны название команды, фактический вклад и числа. Если части команды ещё в работе или архив v2 недоступен, закончи скрипт и черновик с явно помеченными местами для фактов. Контрольные 4.9 км и 8 минут в документе относятся к демонстрационному сценарию. Собственные результаты в финальный PDF переноси только из проверенного прогона. Не объединяй в основной таблице явные пути и автоматический поиск оценщика.

Веди скрипт пакетного прогона, тесты его входа и отчёта, результаты, которые нужны для защиты, и файлы презентации. Покажи, как поровну дать слово пятерым и уложить демонстрацию в 3–4 минуты. Сообщи фактическую готовность и команды воспроизведения.
```
