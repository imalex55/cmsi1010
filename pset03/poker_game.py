from cards import deal, poker_classification

MIN_PLAYERS = 2
MAX_PLAYERS = 10
HAND_SIZE = 5
QUIT_WORDS = {"bye", "exit"}

def get_num_players():
    while True:
        response = input(
            f"Enter the number of players({MIN_PLAYERS}-{MAX_PLAYERS}): "
        ).strip().lower()

        if response in QUIT_WORDS:
            return None

        try:
            num_players = int(response)
        except ValueError:
            print("Invalid input. Please enter a whole number.")
            continue

        if MIN_PLAYERS <= num_players <= MAX_PLAYERS:
            return num_players

        print(
            f"Please enter a number between {MIN_PLAYERS} and {MAX_PLAYERS}."
        )

def play_round(num_players):
    for hand in deal(num_players, HAND_SIZE):
        cards_text = " ".join(str(card) for card in hand)
        print(f"{cards_text} is a {poker_classification(hand)}")

def main(): 
    while True:
        num_players = get_num_players()
        if num_players is None:
            break
        play_round(num_players)
        print()

if __name__ == "__main__":
    main()

