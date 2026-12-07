"""Exactly nine independent criterion entry points."""

from . import (
    input_content_types,
    operations,
    output_content_types,
    parameter_values,
    parameters,
    paths,
    response_properties,
    status_classes,
    status_codes,
)

EXTRACTORS = (
    paths.extract,
    operations.extract,
    parameters.extract,
    parameter_values.extract,
    input_content_types.extract,
    status_classes.extract,
    status_codes.extract,
    response_properties.extract,
    output_content_types.extract,
)
