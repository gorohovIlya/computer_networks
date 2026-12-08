def solve():

    n = int(input("Введите количество звонков: "))
    events = []

    idx = 1
    for _ in range(n):
        call_str = input(
            "Введите время начала и окончания звонка через пробел: "
        ).split()
        start = int(call_str[0])
        end = int(call_str[1])
        idx += 2

        events.append((start, 1))
        events.append((end, -1))

    events.sort()

    current_calls = 0
    max_calls = 0
    best_time = 0

    for time, delta in events:
        current_calls += delta
        if current_calls > max_calls:
            max_calls = current_calls
            best_time = time

    print(best_time)


if __name__ == "__main__":
    solve()
