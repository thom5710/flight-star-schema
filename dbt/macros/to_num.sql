-- BTS leaves numbers blank when they don't apply (a cancelled flight has no
-- arrival delay). Treat blank as NULL, then cast.
{% macro to_num(col, type='double') -%}
    cast(nullif(trim({{ col }}), '') as {{ type }})
{%- endmacro %}

-- BTS writes flags as "0.00" / "1.00". Blank stays NULL.
{% macro to_flag(col) -%}
    (cast(nullif(trim({{ col }}), '') as double) = 1)
{%- endmacro %}
