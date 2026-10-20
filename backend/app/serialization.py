"""Serialization of persistence rows."""
def dump(row):
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}
