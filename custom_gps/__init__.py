import os
import streamlit.components.v1 as components

_component_func = components.declare_component(
    "custom_gps",
    path=os.path.dirname(os.path.abspath(__file__))
)

def get_gps(key=None):
    return _component_func(key=key, default=None)
