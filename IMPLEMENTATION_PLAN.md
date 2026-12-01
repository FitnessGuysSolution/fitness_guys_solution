# Перераспределение самокатов

Техническое задание и промпты для команды из пяти человек. Прототип загружает сценарий benchmark v2, распределяет перевозки своим Greedy, строит пути через A*, исполняет план в симуляции и перестраивает путь при перекрытии. Оценщик v2 проверяет фактически пройденные дороги, а команда показывает этот процесс на защите.

Чтобы начать работу, откройте репозиторий в Codex, передайте этот файл и вставьте блок своей роли. Если работаете без клона, приложите **весь Markdown-файл** вместе с выбранным блоком. Контрольный вход и ожидаемый результат приведены ниже. Для полного прогона положите у себя общий архив v2 и укажите папку, где лежат `benchmark.py`, `manifest.json` и `cases/`. Учебные слайды и исходные правила полезны для защиты, а контракты для написания кода собраны здесь.

| Участник | Работа | Оценка нагрузки | Промпт |
| --- | --- | ---: | --- |
| 1 | Вход v2, общие типы, правила погрузки и выгрузки, экспорт решения | 19% | [Промпт 1](#промпт-1-входные-данные) |
| 2 | A* и вычисление объезда при перекрытии | 21% | [Промпт 2](#промпт-2-маршрутизатор) |
| 3 | Greedy и исполнение рейсов в симуляторе | 24% | [Промпт 3](#промпт-3-greedy-и-симуляция) |
| 4 | Визуализация готовых состояний симуляции | 17% | [Промпт 4](#промпт-4-визуализация) |
| 5 | Прогоны v2, проверка метрик и презентация | 19% | [Промпт 5](#промпт-5-прогоны-и-презентация) |

Доли отражают примерную нагрузку на базовую версию с тестами и защитой. Участник 3 ведёт очередь событий. Проверку остатков он вызывает у участника 1, поиск объезда — у участника 2. Участник 4 получает готовые снимки состояния и отвечает за их показ.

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
  inventory.py         # участник 1, проверка и расчёт погрузки и выгрузки
  routing.py           # участник 2, A* и поиск объезда
  greedy.py            # участник 3, распределение
  simulation.py        # участник 3, очередь событий и выполнение плана
  demo.py              # участник 4, визуализация готовых снимков
  run_benchmarks.py    # участник 5, пакетный прогон и CSV
tests/                 # каждый ведёт тесты своей части в отдельных файлах
  fixtures/edge_closure_detour.json  # участник 1, вход из раздела ниже
docs/presentations/    # участник 5, материал доклада и итоговый PDF
  images/              # участник 4, скриншоты карты для слайдов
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

TruckFrame(node_id: str | None, active_edge: Traversal | None, load: int,
           remaining_edge_ids: tuple[str, ...], visits: tuple[Visit, ...],
           status: str)
SimulationFrame(minute: float, station_stock: dict[str, int],
                closed_edge_ids: frozenset[str], trucks: dict[str, TruckFrame],
                applied_closures: tuple[ClosureEvent, ...],
                reroutes: tuple[tuple[str, Reroute], ...])
```

| Модуль | Функция для соседних модулей |
| --- | --- |
| `benchmark_io.py` | `load_case(path: str \| Path) -> Case`, `parse_case(raw: dict) -> Case`, `to_benchmark_solution(result: SimulationResult) -> dict` |
| `inventory.py` | `apply_stop(stock: int, load: int, *, pickup: int, drop: int, capacity: int) -> tuple[int, int]`. Возвращает новый остаток парковки и новый груз. |
| `routing.py` | `AStarRouter(case: Case)` и `router.find_path(start_node_id, goal_node_id, closed_edge_ids) -> PathResult \| None`. В код планирования и симуляции передаём `router.find_path`. Функция `resolve_leg` использует этот `PathFinder` для начального поиска пути или объезда. |
| `greedy.py` | `plan_greedy(case: Case, find_path: PathFinder, *, strategy: str = "distance") -> Plan` |
| `simulation.py` | `simulate(case: Case, plan: Plan, find_path: PathFinder) -> SimulationResult`. Для пошагового режима `Simulator(case, plan, find_path)` с `snapshot() -> SimulationFrame`, `step() -> SimulationFrame \| None`, свойством `done` и `result() -> SimulationResult`. |

Каждый `Trip` разворачивается в две остановки. Сначала забираем `count` на парковке отправления, затем выгружаем столько же на парковке назначения. К каждой остановке ведёт один участок, который может содержать много рёбер. В `Visit.edge_ids` записывается фактический путь **от предыдущей остановки или стартового узла до этой остановки**, включая все пройденные части до и после объезда. У каждой машины свой список выполненных остановок.

## Участник 1 Обработка входных данных

Первый небольшой коммит содержит `models.py` и `__init__.py` с общими типами, включая `SimulationFrame` и `TruckFrame`. Затем реализуйте расчёт действий на остановке в `inventory.py`, загрузчик и сериализатор.

1. `load_case` открывает файл как UTF-8 с поддержкой BOM, читает JSON и передаёт объект `parse_case`. Ошибки формата должны называть проблемное поле или ID. Необязательные координаты можно оставить `None`.
2. `parse_case` проверяет версию, период, допустимый срок, уникальные непустые строковые ID, ссылки дорог и парковок на узлы, ссылки событий на дороги. Длины и времена проезда должны быть положительными конечными числами, а в `travel_minutes` должны быть все четыре периода. Остатки и цели — целыми неотрицательными числами. Проверьте сумму запасов и целей, вместимость, пустой старт и интервал событий `0 < at_minute < deadline_minutes`. Событие содержит непустой список уникальных ID рёбер. Отсортируйте события по времени. Сохраните все значения времени без округления.
3. `to_benchmark_solution` принимает **полный** `SimulationResult`. Для неполного поднимайте понятный `ValueError`. Для каждого фургона с посещениями сформируйте `{"truck_id": id, "stops": [...]}`. В остановку запишите `station_id`, `pickup`, `drop`, `edge_ids` как список. Для `edge_ids` берите `Visit.edge_ids`. В корне JSON есть только `routes`. Маршруты сортируйте по ID фургона, порядок его посещений сохраняйте.
4. `apply_stop` рассчитывает результат одной остановки на переданных числах. Проверьте целые неотрицательные `stock`, `load`, `pickup`, `drop`, допустимую вместимость и исходный груз. Фургон может отдать только то, что в кузове, и забрать не больше остатка после выгрузки. При ошибке поднимайте `ValueError`. Симулятор применяет оба возвращённых числа только после успешной проверки.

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

apply_stop(stock, load, *, pickup, drop, capacity):
  validate nonnegative counts, positive capacity and initial load <= capacity
  if drop > load or pickup > stock + drop: raise ValueError
  next_load = load - drop + pickup
  if next_load > capacity: raise ValueError
  return stock + drop - pickup, next_load
```

Проверки роли включают загрузку контрольного входа, неверный `node_id` или ID ребра, присутствие `edge_ids: []` на начальной погрузке и отказ экспорта для неполного прогона. Для `apply_stop` проверьте нехватку запаса и груза, переполнение кузова, остановку с выгрузкой и последующей погрузкой. Участник 1 добавляет контрольный JSON из этого документа в `tests/fixtures/`.

## Участник 2 A* и перепланирование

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

В `routing.py` добавьте `resolve_leg`. Симулятор вызывает её, когда фургон находится в узле, а до остановки ещё нужно ехать. Остаток пути уже начинается в этом узле. Если прежний хвост открыт, функция возвращает его. Если в нём перекрыли ребро, вызывайте A* из текущего узла. Возвращайте новый хвост и флаг пересчёта. Симулятор записывает этот флаг и прежние и новые рёбра в журнал. Время закрытия и фактический момент въезда определяет очередь событий участника 3.

```python
def resolve_leg(
    find_path: PathFinder,
    start_node_id: str,
    goal_node_id: str,
    remaining_edge_ids: tuple[str, ...] | None,
    closed_edge_ids: frozenset[str],
) -> tuple[tuple[str, ...] | None, bool]:
    # None в remaining_edge_ids означает первый поиск участка.
    # None в результате означает, что допустимого пути нет.
    if remaining_edge_ids is not None and closed_edge_ids.isdisjoint(remaining_edge_ids):
        return remaining_edge_ids, False
    updated = find_path(start_node_id, goal_node_id, closed_edge_ids)
    return (updated.edge_ids if updated is not None else None), remaining_edge_ids is not None
```

Проверьте `resolve_leg` с подставным `find_path`. Постороннее перекрытие сохраняет прежний хвост без вызова поиска. При перекрытии ребра на пути функция ищет из текущего узла и возвращает `True` в том числе при отсутствии объезда.

## Участник 3 Greedy и симуляция

### Планирование Greedy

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

### Исполнение плана в симуляторе

Держите планирование в `greedy.py`, а исполнение плана в `simulation.py`. Симулятор принимает любой `Plan`, включая заданные вручную рейсы для контрольного примера. Держите общие остатки парковок, время и груз каждого фургона, текущий узел или ребро, номер следующей остановки, оставшийся путь до неё, протокол пройденных рёбер, посещений и объездов. Для погрузки и выгрузки используйте `inventory.apply_stop`. Для поиска и обновления участка используйте `routing.resolve_leg`.

`snapshot()` возвращает `SimulationFrame` без продвижения времени. `step()` обрабатывает один момент виртуального времени и возвращает снимок после него, либо `None`, если симуляция уже закончилась. Значения `applied_closures` и `reroutes` относятся к последнему шагу, список `TruckFrame.visits` накопительный. Справочники в снимке копируются, чтобы его можно было сохранить и безопасно отрисовать позже. Когда машина в дороге, `active_edge` содержит время начала и конца участка, а `node_id` может быть `None`. Статусы фургона — `waiting`, `moving`, `finished` и `stalled`. `result()` возвращает итог после `done`. Обычная функция `simulate` вызывает `step()` до `done`.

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
        new_stock, new_load = apply_stop(stock_at_stop, load,
                                        pickup=pickup, drop=drop, capacity=capacity)
        on ValueError: record the failure, mark truck stalled and break
        commit new_stock and new_load only after validation
        record Visit with all actual edge IDs since previous stop
        reset the leg log and advance to next stop
        continue
      suffix, replanned = resolve_leg(find_path, current node, stop node,
                                      saved suffix, known closed edges)
      if replanned: record the saved suffix and the new suffix
      if suffix is None: mark this truck stalled and retain cargo; break
      take the first edge of the remaining path
      assert edge is connected and open
      if t + period_time(edge) > deadline + EPS: mark stalled; break
      record Traversal(edge_id, t, arrival); append edge to leg log
      enqueue arrival and keep the truck in transit until then; break
    when all its stops are completed, record finish time
  return a snapshot for the demo
```

`complete` означает, что дефицит равен нулю, нет ошибок и невыполненных остановок, все фургоны пусты и срок соблюдён. `distance_km` суммирует длины `Traversal` всех машин. `makespan_minutes` равен максимальному времени окончания фургона. Храните время и ID пройденных дорог в порядке фактического исполнения. Для закрытия в пути сохраните в журнале минуту получения события и минуту объезда, если они различаются. Счётчик объездов для защиты берите из нашего журнала `TruckTrace.reroutes`. При явных `edge_ids` оценщику уже подан готовый фактический путь, поэтому его `reroute_count` может быть нулём.

Проверьте перекрытие до въезда, момент въезда, закрытие уже начатого ребра, отсутствие пути и параллельность фургонов. Для проверки склада используйте начальные остатки из входа и убеждайтесь, что самокаты на парковках и в кузовах сохраняются. Проверьте, что предыдущий снимок состояния остаётся пригодным для отрисовки после следующего шага.

## Участник 4 Визуализация

В `demo.py` принимайте `Case` и готовый `Simulator`. Код запуска может создать симулятор из плана Greedy или фиксированных контрольных рейсов. При открытии окна вызывайте `snapshot()`, по кнопке шага — `step()`. Перерисовывайте только по возвращённому снимку. При `done` показывайте итог из `result()`. Когда модуль симуляции ещё собирается, для макета используйте готовые примеры `SimulationFrame` до закрытия, при закрытии и после объезда.

`demo.py` показывает карту узлов и парковок, легенду фургонов, время, груз, открытые и перекрытые дороги и подсвечивает оставшийся путь. Для каждого фургона показывайте маршрутный лист с остановками, действиями и временем посещений из трассы. Если координат нет, раскладывайте узлы детерминированно по окружности. Хватит кнопок «Начать заново» и «Следующий шаг». Перекрытие в контрольном примере поступает на минуте 1 как запланированное событие во время пошагового прогона. Если Tk недоступен, `--text` печатает те же шаги, изменения маршрутов и итоговые метрики. Флаг `--reference-plan` фиксирует два контрольных рейса для `edge_closure_detour`. Обычный запуск строит план Greedy, правило задаётся `--strategy distance` или `--strategy earliest`, по умолчанию `distance`.

```bash
python -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --reference-plan
python -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --reference-plan --text
```

Для защиты проверьте, что интерфейс показывает `X_D` закрытым на минуте 1, сохраняет отображаемый груз и на минуте 2 рисует новый путь `X_C, C_D`. После завершения на экране должны быть фактические 4,9 км и 8 минут. Подготовьте скриншоты до и после объезда в `docs/presentations/images/` для участника 5.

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

Каждый участник работает в своей ветке и открывает Pull Request со своей частью. В первые 20 минут согласуйте `Plan`, `SimulationFrame`, `apply_stop` и `resolve_leg`. Участники 1 и 2 передают небольшие общие модули для интеграции первыми, а участник 4 начинает карту на примерах `SimulationFrame`. Для тестов используйте `python -m unittest discover -s tests -v`. Пока соседние PR собираются, проверяйте свои модули на согласованных данных и заглушках в тестах.

1. **Первый сквозной запуск.** Участник 3 сначала проводит фиксированные рейсы через симулятор, чтобы участник 4 мог подключить карту, пока пишется Greedy. Подключите загрузчик, A*, экспорт и оценщик. Добейтесь 4,9 км и 8 минут на контрольном примере.
2. **Первый рабочий алгоритм.** Подключите собственный Greedy. Запустите короткий набор easy, medium и hard, затем весь корпус. Исправляйте ошибки валидности и случаи, где оба правила оставили неполный план, до работы над улучшениями. Для демонстрации Greedy выберите правило, которое прошло тест на показываемом сценарии, и назовите его.
3. **Защита.** Зафиксируйте рабочую версию карты и команды запуска. Последний час оставьте на полный прогон, перенос фактических цифр в PDF и репетицию. На репетиции каждый объясняет свою часть и проверяет, что демонстрация воспроизводится.

## Промпты для Codex

Каждый блок — самостоятельная постановка задачи при приложенном файле. Передавайте Codex этот документ и только промпт своей роли. Если соседний модуль ещё не появился, используйте в тесте минимальные данные или функцию с согласованной сигнатурой. После объединения Pull Request запустите общий сценарий.

### Промпт 1 Входные данные

```text
Я участник 1 проекта FitnessGuysSolution/fitness_guys_solution. Реализуй мою часть в открытом клоне репозитория. Сначала прочитай IMPLEMENTATION_PLAN.md, особенно разделы «Архитектура и форматы», «Участник 1 Обработка входных данных» и «Контрольный сценарий». Это договорённость с четырьмя участниками, поэтому сохрани указанные имена типов, полей и функций.

Создай scooter_rebalance/__init__.py, models.py, benchmark_io.py и inventory.py. Сначала запиши общие dataclass в models.py, включая SimulationFrame и TruckFrame для визуализации, и типы Plan и PathFinder, чтобы команда могла взять их первым коммитом. Реализуй load_case(path), parse_case(raw) и to_benchmark_solution(result). Разбирай JSON v2 с UTF-8 BOM или без него, проверяй схему и ссылки, различай ID парковок и узлов. Сохраняй направленные рёбра, времена по периодам и порядок событий. Входные справочники не меняются при работе алгоритмов.

Экспортируй только полный SimulationResult. На каждое посещение запиши station_id, pickup, drop и edge_ids из фактической трассы, даже если список рёбер пуст. Добавь tests/fixtures/edge_closure_detour.json из документа и тесты роли. Проверь загрузку примера, понятную ошибку при неизвестном узле или дороге, экспорт пустого edge_ids и отказ при неполном результате. Сохрани исходный архив v2 как внешний вход.

В inventory.py реализуй apply_stop(stock, load, *, pickup, drop, capacity). Сначала проверь исходный груз, запас, допустимость выгрузки и погрузки, затем верни новый остаток и груз. При ошибке подними ValueError. Это чистая функция для симулятора участника 3. Проверь нехватку запаса или груза, превышение вместимости и порядок действий. Веди указанные модули, fixture и тесты своей роли. Передай команде общие типы и apply_stop для ранней интеграции.
```

### Промпт 2 Маршрутизатор

```text
Я участник 2 проекта FitnessGuysSolution/fitness_guys_solution. Напиши A* и перепланирование в scooter_rebalance/routing.py. Прочитай IMPLEMENTATION_PLAN.md, разделы «Типы и интерфейсы Python» и «Участник 2 A* и перепланирование». Сохрани AStarRouter(case) и метод find_path(start_node_id, goal_node_id, closed_edge_ids), который возвращает PathResult с tuple ID рёбер, минутами и километрами либо None для недостижимой цели. Greedy и симулятор будут передавать этот метод как PathFinder.

Построй направленную смежность, считай основной вес по travel_minutes[case.period], при равном времени выбирай меньший пробег. Используй heapq, лучшие пары затрат и родительские рёбра. Вычисли безопасную эвристику из коэффициента alpha по формулам документа или используй h=0 при отсутствии пригодных координат. Пропускай все ID из переданного frozenset закрытий. Возвращай нулевой результат для одинаковых известных узлов. Кэш допустим для одного сценария при условии, что набор закрытий входит в ключ. События раскрывает симулятор. Этот модуль в них не заглядывает.

Добавь resolve_leg(find_path, start_node_id, goal_node_id, remaining_edge_ids, closed_edge_ids) по коду из документа. Верни открытый хвост без повторного поиска. Если закрыли ребро хвоста, вычисли новый путь из узла, в котором уже находится фургон, и верни флаг пересчёта. Если пути нет, верни None с соответствующим флагом. Передай этот небольшой модуль участнику 3 для сквозного прогона.

Добавь тесты для пути A → X → D утром, обхода X → C → D, выбора вечером, недостижимого и нулевого пути. Проверь, что resolve_leg сохраняет хвост при постороннем перекрытии и вызывает поиск при препятствии на пути. Если общий fixture ещё не добавлен, собери маленький граф в тесте. Меняй routing.py и тесты маршрутизации и перепланирования.
```

### Промпт 3 Greedy и симуляция

```text
Я участник 3 проекта FitnessGuysSolution/fitness_guys_solution. Реализуй собственное жадное распределение в scooter_rebalance/greedy.py и исполнение готового плана в simulation.py. Прочитай IMPLEMENTATION_PLAN.md, разделы «Типы и интерфейсы Python», «Участник 3 Greedy и симуляция» и «Контрольный сценарий». Сохрани plan_greedy(case, find_path, *, strategy="distance") -> Plan. Вход Case не меняй. Рейс Trip содержит ID исходной и целевой парковок и count, весь груз одного рейса разгружается в одном месте.

Вычисли balance=available-target. На каждом шаге перебери парковки с избытком и дефицитом и доступные фургоны. Через переданный find_path оцени оба участка от текущей прогнозируемой позиции к погрузке и с грузом к выгрузке. На этапе оценки передавай пустой набор перекрытий. q = min(избыток, дефицит, вместимость). Исключай кандидатов без пути или с прогнозом позже дедлайна. Для distance используй ключ (дополнительные км/q, время завершения, truck_id, source_id, destination_id), для earliest поменяй первые два элемента местами. Добавь выбранный Trip нужному фургону, обнови прогнозируемую позицию, время и balance, повторяй до исчерпания допустимых кандидатов. Возвращай кортежи рейсов по ID используемого фургона. Фактические дороги добавит симулятор.

Сначала выполни в simulation.py сквозной проход с фиксированными рейсами из контрольного примера. Реализуй simulate(case, plan, find_path) и Simulator со snapshot(), step(), done и result(). Используй inventory.apply_stop для проверки и расчёта остатков, routing.resolve_leg для поиска пути к остановке и объезда. Твоя часть — очередь событий, положение и груз фургонов, своевременное раскрытие перекрытий, выполнение рейсов и записи Traversal, Visit и Reroute. В Visit.edge_ids записывай весь фактический путь до остановки. Во время движения доводи фургон до конца ребра, новым въездам на закрытое ребро препятствуй. Для интерфейса участника 4 возвращай копии состояния в SimulationFrame. При невозможности доехать сохраняй груз и статус неполного выполнения.

Проверь Greedy на маленьких входах, разбивке партии больше 10 и обоих правилах выбора. Проверь симулятор на параллельных рейсах, закрытии в момент въезда и во время проезда, недостижимом пути и сохранении самокатов. Используй подставной PathFinder для изолированных тестов, готовые apply_stop и resolve_leg возьми из веток участников 1 и 2. Для контрольных рейсов ожидаются 4.9 км, 8 минут и объезд из X. Веди greedy.py, simulation.py и их тесты. Подключи собственный Greedy после рабочего прохода с фиксированными рейсами. Tabu Search добавляй только после общей проверки и при наличии времени.
```

### Промпт 4 Визуализация

```text
Я участник 4 проекта FitnessGuysSolution/fitness_guys_solution. Реализуй визуализацию в scooter_rebalance/demo.py. Прочитай IMPLEMENTATION_PLAN.md, разделы «Типы и интерфейсы Python», «Участник 4 Визуализация» и «Контрольный сценарий». Мой интерфейс получает Case и готовые SimulationFrame от Simulator участника 3. Используй snapshot() для первого кадра, step() для кнопки «Следующий шаг», done и result() для итогов. Для кнопки «Начать заново» создавай новый экземпляр симулятора. Пока симулятор не готов, делай интерфейс на примерах готовых снимков состояния.

Сделай простую карту Tk с дорогами, парковками, текущим и целевым запасом, фургонами и грузом. Выдели закрытые дороги и текущий остаток пути, покажи журнал объездов и маршрутный лист с временем посещений. Если координат нет, раскладывай узлы детерминированно. Если Tk недоступен, используй --text для отображения тех же снимков. Добавь --case, --strategy и --reference-plan. Код запуска связывает готовые модули, а отрисовка работает с готовыми данными и результатами симулятора.

Веди demo.py, проверки отображения и скриншоты для презентации. Покажи, что в сценарии edge_closure_detour дорога краснеет на минуте 1, фургон с грузом получает новый путь из X на минуте 2, а итоговый экран выводит 4.9 км и 8 минут. Подготовь кадры до и после объезда в docs/presentations/images/ и передай участнику 5. Оставь точную команду показа.
```

### Промпт 5 Прогоны и презентация

```text
Я участник 5 проекта FitnessGuysSolution/fitness_guys_solution. Сделай пакетную проверку и материалы защиты. Прочитай IMPLEMENTATION_PLAN.md, разделы «Цель и критерии готовности», «Участник 5 Прогоны и презентация» и «Контрольный сценарий». Соблюдай указанные CLI и CSV-формат.

Создай scooter_rebalance/run_benchmarks.py с --benchmark-dir, --output, повторяемым --case-id и необязательным --solutions-dir. Загружай manifest.json из распакованного v2. Для каждого выбранного сценария прогони distance и earliest с одинаковым A* и симулятором. Для полных результатов экспортируй edge_ids на каждой остановке, проверяй официальным evaluate на исходном JSON и сверяй километры, время и полноту. При неполноте или ошибке добавляй диагностическую строку и продолжай следующий прогон. Запиши строку selected с лучшим полным решением и правилом, которое его дало. Убедись, что неполный distance не мешает вернуть проверенный earliest. CSV сохраняй и при ненулевом коде. Команду короткого запуска возьми из документа. После интеграции выполни короткий и полный прогоны, проверь число случаев по манифесту и собери таблицу easy/medium/hard с долей полных решений, пробегом и временем.

Подготовь в docs/presentations/ план доклада и редактируемый материал с ролями, алгоритмами Greedy и A*, benchmark, плюсами и минусами, дальнейшими шагами, ссылкой на GitHub и сценарием живого показа. Прочитай docs/presentations/README.md, посмотри указанный там PDF-референс и оформи слайды по гайду. Собери TeamName.PDF, когда известны название команды, фактический вклад и числа. Если части команды ещё в работе или архив v2 недоступен, закончи скрипт и черновик с явно помеченными местами для фактов. Контрольные 4.9 км и 8 минут в документе относятся к демонстрационному сценарию. Собственные результаты в финальный PDF переноси только из проверенного прогона. Не объединяй в основной таблице явные пути и автоматический поиск оценщика.

Веди скрипт пакетного прогона, тесты его входа и отчёта, результаты, которые нужны для защиты, и файлы презентации. Для слайдов с демонстрацией используй кадры из docs/presentations/images/, которые готовит участник 4. Покажи, как дать слово пятерым и уложить демонстрацию в 3–4 минуты. Сообщи фактическую готовность и команды воспроизведения.
```
