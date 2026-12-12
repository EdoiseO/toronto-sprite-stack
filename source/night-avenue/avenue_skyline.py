"""Registry shared by the city renderer and the voxel sprite exporter."""
from avenue_commercial import MODELS as COMMERCIAL
from avenue_corner import MODELS as CORNER
from avenue_glasshouse import MODELS as OFFICE
from avenue_residences import MODELS as RESIDENCES


NEW_BUILDINGS = {**COMMERCIAL, **CORNER, **OFFICE, **RESIDENCES}
BUILDING_LABELS = {
    'clock-tower': 'Clock tower',
    'glass-tower': 'Glass office tower',
    'mansion-tower': 'Mansion apartments',
    'market-hall': 'Market hall',
    'corner-hotel': 'Corner hotel',
    'balcony-flats': 'Balcony flats',
}
