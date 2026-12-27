from .commerce import initialize, records

if __name__ == '__main__':
    initialize()
    print(f"Seeded {len(records('restaurants'))} restaurants and {len(records('dishes'))} dishes.")
