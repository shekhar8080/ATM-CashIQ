from sqlalchemy import text

class Repository:
    def __init__(self, engine):
        self.engine = engine

    def rows(self, sql, params=None):
        with self.engine.connect() as conn:
            return [dict(row) for row in conn.execute(text(sql), params or {}).mappings()]

    def page(self, sql, filters, order, limit, offset):
        # SQL fragments are defined by application code, never supplied by clients.
        where = ' WHERE ' + ' AND '.join(k + ' = :p' + str(i) for i,k in enumerate(filters)) if filters else ''
        params = {'p'+str(i): v for i,v in enumerate(filters.values())}
        params.update(limit=limit, offset=offset)
        rows = self.rows(sql + where + ' ORDER BY ' + order + ' LIMIT :limit OFFSET :offset', params)
        return {'items': rows, 'limit': limit, 'offset': offset, 'returned': len(rows)}

def get_repository():
    from database.connection import engine
    return Repository(engine)
