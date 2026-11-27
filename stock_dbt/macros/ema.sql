{% macro ema(series_col, alpha_expr) %}
    arrayFold(
        (acc, x) -> ({{ alpha_expr }}) * toFloat64(x) + (1 - ({{ alpha_expr }})) * acc,
        {{ series_col }},
        toFloat64(arrayElement({{ series_col }}, 1))
    )
{% endmacro %}