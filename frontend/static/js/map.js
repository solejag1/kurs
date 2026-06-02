/**
 * map.js — интеграция с Yandex Maps.
 * Показывает рестораны на карте с метками.
 */

let ymap = null;

/**
 * Инициализируем карту как только Yandex Maps API загрузится.
 * ymaps.ready() — колбэк вызывается после загрузки API.
 */
ymaps.ready(initMap);

async function initMap() {
    // Дожидаемся загрузки ресторанов (они могут ещё грузиться)
    let attempts = 0;
    while (state.restaurants.length === 0 && attempts < 20) {
        await new Promise(r => setTimeout(r, 300));
        attempts++;
    }

    // Ищем рестораны с координатами
    const withCoords = state.restaurants.filter(r => r.latitude && r.longitude);

    // Центр карты: первый ресторан или Москва по умолчанию
    const center = withCoords.length > 0
        ? [withCoords[0].latitude, withCoords[0].longitude]
        : [55.7522, 37.6156]; // Москва

    ymap = new ymaps.Map('yandexMap', {
        center,
        zoom: withCoords.length > 1 ? 11 : 14,
        controls: ['zoomControl', 'fullscreenControl', 'geolocationControl'],
    });

    // Добавляем метки для каждого ресторана
    withCoords.forEach(restaurant => {
        const placemark = new ymaps.Placemark(
            [restaurant.latitude, restaurant.longitude],
            {
                balloonContentHeader: `<b>🍽️ ${restaurant.name}</b>`,
                balloonContentBody: `
                    <p>📍 ${restaurant.address}</p>
                    <p>📞 ${restaurant.phone}</p>
                    <p>🕐 ${restaurant.open_time} – ${restaurant.close_time}</p>
                    ${restaurant.description
                        ? `<p style="margin-top:6px;color:#666">${restaurant.description}</p>`
                        : ''
                    }
                `,
                balloonContentFooter: `
                    <button onclick="fillSearchRestaurant(${restaurant.id})" 
                            style="background:#e8472a;color:white;border:none;padding:6px 14px;
                                   border-radius:6px;cursor:pointer;font-weight:600;margin-top:8px">
                        Забронировать
                    </button>
                `,
                hintContent: restaurant.name,
            },
            {
                preset: 'islands#redFoodIcon',
                iconColor: '#e8472a',
            }
        );

        ymap.geoObjects.add(placemark);
    });

    // Если несколько ресторанов — подгоняем масштаб
    if (withCoords.length > 1) {
        ymap.setBounds(ymap.geoObjects.getBounds(), { checkZoomRange: true, zoomMargin: 50 });
    }

    // Если нет ресторанов с координатами — скрываем секцию карты
    if (withCoords.length === 0) {
        document.getElementById('map-section').style.display = 'none';
    }
}

/**
 * Показывает конкретный ресторан на карте — вызывается из карточки ресторана.
 */
function showOnMap(restaurantId) {
    const restaurant = state.restaurants.find(r => r.id === restaurantId);
    if (!restaurant || !restaurant.latitude || !ymap) return;

    // Плавно перемещаем карту
    ymap.setCenter([restaurant.latitude, restaurant.longitude], 16, {
        duration: 500,
    });

    // Открываем балун метки этого ресторана
    ymap.geoObjects.each(obj => {
        const coords = obj.geometry.getCoordinates();
        if (
            Math.abs(coords[0] - restaurant.latitude) < 0.0001 &&
            Math.abs(coords[1] - restaurant.longitude) < 0.0001
        ) {
            obj.balloon.open();
        }
    });

    // Прокручиваем до карты
    document.getElementById('map-section').scrollIntoView({ behavior: 'smooth' });
}
