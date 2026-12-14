from presidio_analyzer import AnalyzerEngine


def main() -> None:
    analyzer = AnalyzerEngine()
    text = "My email is test@example.com"
    results = analyzer.analyze(text=text, language="en")

    if not results:
        raise SystemExit("Smoke test failed: no entities detected.")

    for result in results:
        print(result)


if __name__ == "__main__":
    main()
