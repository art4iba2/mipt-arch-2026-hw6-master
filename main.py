from converters import UsdCnyConverter, UsdEurConverter, UsdGbpConverter, UsdRubConverter


def main() -> None:
    amount = float(input("Введите значение в USD:\n"))

    converters = [
        UsdRubConverter(cache_file="exchange_rates.json"),
        UsdEurConverter(cache_file="exchange_rates.json"),
        UsdGbpConverter(cache_file="exchange_rates.json"),
        UsdCnyConverter(cache_file="exchange_rates.json"),
    ]

    for converter in converters:
        converted = converter.convert(amount)
        print(f"{amount} USD to {converter.target_currency}: {converted}")

if __name__ == "__main__":
    main()