"""
CoviScope dataset query engine.

Provides controlled, read-only analytical operations
for AI Assistant.
"""

import pandas as pd
import math

TEXT_COLUMNS = [
    "country",
    "continent"
]

NUMERIC_COLUMNS = [
    "cases",
    "deaths",
    "population",
    "active"
]

ALLOWED_COLUMNS = TEXT_COLUMNS + NUMERIC_COLUMNS

COUNTRY_ALIASES = {
    "united states": "usa",
    "united states of america": "usa",
    "us": "usa",
    "united kingdom": "uk",
    "great britain": "uk",
    "south korea": "s. korea",
    "russia": "russia",
    "libya": "libyan arab jamahiriya",
    "syria": "syrian arab republic",
    "oceania": "australia-oceania"
}


def normalize_name(column, value):
    """Convert common names into dataset labels."""

    value = value.strip().casefold()

    if column == "country":
        return COUNTRY_ALIASES.get(value, value)

    if column == "continent" and value == "oceania":
        return "australia-oceania"

    return value


def prepare_dataset(df):
    """Prepare a safe copy of the dataset for analysis."""

    columns = [
        column for column in ALLOWED_COLUMNS
        if column in df.columns
    ]

    data = df[columns].copy()

    for column in NUMERIC_COLUMNS:
        if column in data.columns:
            data[column] = pd.to_numeric(
                data[column],
                errors="coerce"
            )

    return data

def filter_dataset(df, filters=None):
    """Filter the dataset using controlled conditions."""

    data = prepare_dataset(df)

    if not filters:
        return data

    for condition in filters:

        column = condition["column"]
        operator = condition["operator"]
        value = condition["value"]

        if column not in ALLOWED_COLUMNS or column not in data.columns:
            raise ValueError(f"Invalid column: {column}")

        if column in TEXT_COLUMNS:

            if not isinstance(value, str):
                raise ValueError("A text value is required.")

            text = data[column].astype("string").str.casefold()
            value = normalize_name(column, value)

            if operator == "eq":
                data = data[text.eq(value).fillna(False)]

            elif operator == "ne":
                data = data[text.ne(value).fillna(False)]

            elif operator == "contains":
                data = data[
                    text.str.contains(
                        value,
                        regex=False,
                        na=False
                    )
                ]

            else:
                raise ValueError("Invalid text operator.")

        elif column in NUMERIC_COLUMNS:

            value = float(value)

            if operator == "eq":
                data = data[data[column] == value]

            elif operator == "ne":
                data = data[
                    data[column].notna() &
                    (data[column] != value)
                ]

            elif operator == "gt":
                data = data[data[column] > value]

            elif operator == "gte":
                data = data[data[column] >= value]

            elif operator == "lt":
                data = data[data[column] < value]

            elif operator == "lte":
                data = data[data[column] <= value]

            else:
                raise ValueError("Invalid numeric operator.")

    return data

def calculate_statistic(df, operation, column=None, filters=None):
    """Calculate a statistic from the filtered dataset."""

    data = filter_dataset(df, filters)

    if operation == "count":
        return len(data)

    if column not in NUMERIC_COLUMNS or column not in data.columns:
        raise ValueError("Invalid numeric column.")

    values = data[column].dropna()

    if values.empty:
        return None

    operations = {
        "sum": values.sum,
        "mean": values.mean,
        "median": values.median,
        "min": values.min,
        "max": values.max,
        "std": values.std,
        "variance": values.var,
        "range": lambda: values.max() - values.min()
    }

    if operation not in operations:
        raise ValueError("Unsupported statistical operation.")

    result = operations[operation]()

    if pd.isna(result):
        return None

    return round(float(result), 2)

def rank_records(df, column, limit=5, ascending=False, filters=None):
    """Return the highest or lowest ranked records."""

    data = filter_dataset(df, filters)

    if column not in NUMERIC_COLUMNS or column not in data.columns:
        raise ValueError("Invalid ranking column.")

    if type(limit) is not int or not 1 <= limit <= 231:
        raise ValueError("Limit must be between 1 and 231.")

    if type(ascending) is not bool:
        raise ValueError("Invalid sorting direction.")

    ranked = (
        data.dropna(subset=[column])
        .sort_values(
            by=[column, "country"],
            ascending=[ascending, True]
        )
        .head(limit)
    )

    return ranked.reset_index(drop=True)

def compare_records(df, category, values, filters=None):
    """Retrieve records for selected countries or continents."""

    data = filter_dataset(df, filters)

    if category not in TEXT_COLUMNS or category not in data.columns:
        raise ValueError("Invalid comparison category.")

    if not isinstance(values, list) or len(values) < 2:
        raise ValueError("Provide at least two values to compare.")

    if not all(isinstance(value, str) for value in values):
        raise ValueError("Comparison values must be text.")

    selected_values = [
    normalize_name(category, value)
    for value in values
    ]
    result = data[
        data[category]
        .astype("string")
        .str.casefold()
        .isin(selected_values)
    ]

    return result.reset_index(drop=True)

def aggregate_records(
    df,
    group_by,
    operation,
    column=None,
    filters=None,
    ascending=False
):
    """Group records and calculate statistics for each group."""

    data = filter_dataset(df, filters)

    if group_by not in TEXT_COLUMNS or group_by not in data.columns:
        raise ValueError("Invalid grouping column.")

    if type(ascending) is not bool:
        raise ValueError("Invalid sorting direction.")

    if operation == "count":

        result = (
            data.groupby(group_by)
            .size()
            .reset_index(name="result")
        )

    else:

        if column not in NUMERIC_COLUMNS or column not in data.columns:
            raise ValueError("Invalid numeric column.")

        allowed_operations = [
            "sum",
            "mean",
            "median",
            "min",
            "max",
            "std",
            "var"
        ]

        if operation == "variance":
            operation = "var"

        if operation not in allowed_operations:
            raise ValueError("Invalid aggregation operation.")

        grouped = data.groupby(group_by)[column]

        if operation == "sum":
            result = grouped.sum(min_count=1)
        else:
            result = grouped.agg(operation)

        result = result.reset_index(name="result")

    result["result"] = result["result"].round(2)

    return result.sort_values(
        by=["result", group_by],
        ascending=[ascending, True]
    ).reset_index(drop=True)

def calculate_ratio(
    df,
    numerator,
    denominator,
    multiplier=100,
    filters=None,
    group_by=None
):
    """Calculate ratios, percentages and population-based rates."""

    data = filter_dataset(df, filters)

    if numerator not in NUMERIC_COLUMNS:
        raise ValueError("Invalid numerator column.")

    if denominator not in NUMERIC_COLUMNS:
        raise ValueError("Invalid denominator column.")

    if multiplier not in [1, 100, 1000, 100000, 1000000]:
        raise ValueError("Invalid multiplier.")

    data = data.dropna(
        subset=[numerator, denominator]
    )

    data = data[data[denominator] > 0]

    if group_by is not None:

        if group_by not in TEXT_COLUMNS:
            raise ValueError("Invalid grouping column.")

        data = (
            data.groupby(group_by)[
                list(dict.fromkeys([numerator, denominator]))
            ]
            .sum()
            .reset_index()
        )

    data["result"] = (
        data[numerator] /
        data[denominator] *
        multiplier
    ).round(4)

    return data.sort_values(
        "result",
        ascending=False
    ).reset_index(drop=True)

def calculate_percentage(df, column, filters=None):
    """Calculate the selected records' contribution to the total."""

    data = prepare_dataset(df)

    if column not in NUMERIC_COLUMNS:
        raise ValueError("Invalid numeric column.")

    total = data[column].sum(min_count=1)

    selected = filter_dataset(data, filters)

    if selected.empty:
        return None

    selected_total = selected[column].sum(min_count=1)

    if pd.isna(total) or total == 0:
        return None

    if pd.isna(selected_total):
        return None

    return round(
        float(selected_total / total * 100),
        4
    )

def calculate_correlation(
    df,
    column1,
    column2,
    filters=None
):
    """Calculate Pearson correlation between two numeric columns."""

    data = filter_dataset(df, filters)

    if column1 not in NUMERIC_COLUMNS:
        raise ValueError("Invalid first column.")

    if column2 not in NUMERIC_COLUMNS:
        raise ValueError("Invalid second column.")

    valid_data = data.dropna(
        subset=[column1, column2]
    )

    if len(valid_data) < 2:
        return None

    result = valid_data[column1].corr(
        valid_data[column2]
    )

    if pd.isna(result):
        return None

    return round(float(result), 4)

def compare_to_average(df, column, direction="above", filters=None):
    """Retrieve records above or below the selected average."""

    data = filter_dataset(df, filters)

    if column not in NUMERIC_COLUMNS:
        raise ValueError("Invalid numeric column.")

    if direction not in ["above", "below"]:
        raise ValueError("Invalid comparison direction.")

    average = data[column].mean()

    if direction == "above":
        result = data[data[column] > average]
    else:
        result = data[data[column] < average]

    result = result.copy()
    result["average"] = round(average, 2)

    return result.sort_values(
        column,
        ascending=(direction == "below")
    ).reset_index(drop=True)

def validate_query(query):
    """Validate the structure and filters of an AI-generated query."""

    if not isinstance(query, dict):
        raise ValueError("Invalid query structure.")

    if set(query) != {"operation", "parameters"}:
        raise ValueError("Unexpected query fields.")

    if not isinstance(query["operation"], str):
        raise ValueError("Invalid operation.")

    parameters = query["parameters"]

    if not isinstance(parameters, dict):
        raise ValueError("Invalid parameters.")

    filters = parameters.get("filters", [])

    if filters is None:
        filters = []

    if not isinstance(filters, list) or len(filters) > 10:
        raise ValueError("Invalid filters.")

    for condition in filters:

        if not isinstance(condition, dict):
            raise ValueError("Invalid filter condition.")

        if set(condition) != {"column", "operator", "value"}:
            raise ValueError("Invalid filter fields.")

        column = condition["column"]
        operator = condition["operator"]
        value = condition["value"]

        if column not in ALLOWED_COLUMNS:
            raise ValueError("Invalid filter column.")

        if column in TEXT_COLUMNS:

            if operator not in ["eq", "ne", "contains"]:
                raise ValueError("Invalid text operator.")

            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid text value.")

            if len(value) > 200:
                raise ValueError("Text value is too long.")

        else:

            if operator not in ["eq", "ne", "gt", "gte", "lt", "lte"]:
                raise ValueError("Invalid numeric operator.")

            if type(value) not in (int, float):
                raise ValueError("Invalid numeric value.")

            if not math.isfinite(value):
                raise ValueError("Numeric value must be finite.")

def execute_query(df, query):
    """Validate and execute a permitted analytical operation."""

    validate_query(query)

    if not isinstance(query, dict):
        raise ValueError("Query must be a dictionary.")

    operation = query.get("operation")
    parameters = query.get("parameters", {})

    if not isinstance(parameters, dict):
        raise ValueError("Invalid query parameters.")

    allowed_operations = {
        "filter": filter_dataset,
        "statistic": calculate_statistic,
        "rank": rank_records,
        "compare": compare_records,
        "aggregate": aggregate_records,
        "ratio": calculate_ratio,
        "percentage": calculate_percentage,
        "correlation": calculate_correlation,
        "compare_average": compare_to_average
    }

    if not isinstance(operation, str):
        raise ValueError("Invalid operation.")

    if operation not in allowed_operations:
        raise ValueError("Unsupported query operation.")

    function = allowed_operations[operation]

    try:
        return function(df, **parameters)

    except (TypeError, KeyError, ValueError) as error:
        raise ValueError(
            f"Invalid query parameters: {error}"
        ) from error