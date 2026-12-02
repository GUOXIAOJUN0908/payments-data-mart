{# Source systems log UTC. Singapore is UTC+8 all year (no daylight saving), so a fixed offset is exact. #}
{% macro to_sgt(column) -%}
    ({{ column }} + interval 8 hour)
{%- endmacro %}
