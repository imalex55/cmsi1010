import random

secret = random.randint(1, 1000)
attempts = 0

while True:
    response = input(
        "Guess a number from 1 to 1000 (type 'bye' or 'exit' to quit): "
    )
    response = response.strip().lower()

    if response in ("bye", "exit"):
        break

    if not response.isdigit():
        print("Please enter a valid number")
        continue

    guess = int(response)
    attempts += 1

    if guess > secret:
        print("Too high!")
    elif guess < secret:
        print("Too low!")
    else:
        print(f"Congratulations! You guessed the number! Attempts: {attempts}")
        secret = random.randint(1, 1000)
        attempts = 0