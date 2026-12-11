from uuid import UUID, uuid4

from app.models.avaliacao import Avaliacao
from app.services.avaliacao_media import media_do_hotel, medias_por_hotel


def criar_cidade(admin_client, nome="Quixada", uf="CE"):
    response = admin_client.post(
        "/api/v1/cidades",
        json={"nome": nome, "uf": uf},
    )

    assert response.status_code == 201
    return response.json()


def criar_hotel(admin_client, cidade_id, nome="Hotel Central"):
    response = admin_client.post(
        "/api/v1/hoteis",
        json={
            "nome": nome,
            "endereco": "Rua Principal, 100",
            "estrelas": 4,
            "cidade_id": cidade_id,
            "diaria": "R$ 150",
        },
    )

    assert response.status_code == 201
    return response.json()


def registrar_avaliacao(db_session, hotel_id, nota):
    db_session.add(
        Avaliacao(
            reserva_id=uuid4(),
            hotel_id=hotel_id,
            cliente_email="cliente@hotel.com",
            nota=nota,
            comentario=None,
        )
    )
    db_session.commit()


def test_hotel_sem_avaliacao_retorna_media_nula(admin_client):
    cidade = criar_cidade(admin_client)
    hotel = criar_hotel(admin_client, cidade["id"])

    response = admin_client.get(f"/api/v1/hoteis/{hotel['id']}")

    assert response.status_code == 200
    assert response.json()["media_avaliacoes"] is None
    assert response.json()["total_avaliacoes"] == 0


def test_detalhe_do_hotel_traz_media_e_total(admin_client, db_session):
    cidade = criar_cidade(admin_client)
    hotel = criar_hotel(admin_client, cidade["id"])

    registrar_avaliacao(db_session, UUID(hotel["id"]), 5)
    registrar_avaliacao(db_session, UUID(hotel["id"]), 4)

    response = admin_client.get(f"/api/v1/hoteis/{hotel['id']}")

    assert response.status_code == 200
    assert response.json()["media_avaliacoes"] == 4.5
    assert response.json()["total_avaliacoes"] == 2


def test_listagem_traz_media_de_cada_hotel(admin_client, db_session):
    cidade = criar_cidade(admin_client)
    avaliado = criar_hotel(admin_client, cidade["id"], "Hotel Avaliado")
    sem_nota = criar_hotel(admin_client, cidade["id"], "Hotel Sem Nota")

    registrar_avaliacao(db_session, UUID(avaliado["id"]), 3)

    response = admin_client.get("/api/v1/hoteis")

    assert response.status_code == 200

    por_id = {item["id"]: item for item in response.json()}

    assert por_id[avaliado["id"]]["media_avaliacoes"] == 3.0
    assert por_id[avaliado["id"]]["total_avaliacoes"] == 1
    assert por_id[sem_nota["id"]]["media_avaliacoes"] is None
    assert por_id[sem_nota["id"]]["total_avaliacoes"] == 0


def test_media_ignora_avaliacoes_de_outro_hotel(admin_client, db_session):
    cidade = criar_cidade(admin_client)
    hotel_a = criar_hotel(admin_client, cidade["id"], "Hotel A")
    hotel_b = criar_hotel(admin_client, cidade["id"], "Hotel B")

    registrar_avaliacao(db_session, UUID(hotel_a["id"]), 5)
    registrar_avaliacao(db_session, UUID(hotel_b["id"]), 1)

    media, total = media_do_hotel(db_session, UUID(hotel_a["id"]))

    assert media == 5.0
    assert total == 1


def test_media_arredonda_para_uma_casa(admin_client, db_session):
    cidade = criar_cidade(admin_client)
    hotel = criar_hotel(admin_client, cidade["id"])

    for nota in (5, 4, 4):
        registrar_avaliacao(db_session, UUID(hotel["id"]), nota)

    media, total = media_do_hotel(db_session, UUID(hotel["id"]))

    assert media == 4.3
    assert total == 3


def test_medias_sem_ids_retorna_vazio(db_session):
    assert medias_por_hotel(db_session, []) == {}


def test_atualizar_hotel_mantem_media(admin_client, db_session):
    cidade = criar_cidade(admin_client)
    hotel = criar_hotel(admin_client, cidade["id"])

    registrar_avaliacao(db_session, UUID(hotel["id"]), 5)

    response = admin_client.put(
        f"/api/v1/hoteis/{hotel['id']}",
        json={"nome": "Hotel Renovado"},
    )

    assert response.status_code == 200
    assert response.json()["media_avaliacoes"] == 5.0
    assert response.json()["total_avaliacoes"] == 1