from motor.motor_asyncio import AsyncIOMotorDatabase

COLECAO_AUDITORIA = "logs_auditoria"


class AuditoriaRepository:
    def __init__(self, mongo_db: AsyncIOMotorDatabase):
        self.collection = mongo_db[COLECAO_AUDITORIA]

    async def contar(self, filtro: dict) -> int:
        return await self.collection.count_documents(filtro)

    async def listar(
        self, filtro: dict, direcao: int, pular: int, limite: int
    ) -> list[dict]:
        cursor = (
            self.collection.find(filtro)
            .sort([("timestamp", direcao), ("_id", direcao)])
            .skip(pular)
            .limit(limite)
        )
        return await cursor.to_list(length=limite)