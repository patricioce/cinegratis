import json
LUM='https://lumiton.ar/agenda-presencial/'
NAC='https://www.argentina.gob.ar/noticias/cine-en-noviembre'
NOR='https://norteenlinea.com/el-mejor-cine-tango-y-mate-diez-dias-de-cultura-en-la-ciudad/'
SCL='https://otroscines.com/post/toda-la-programacion-de-la-7a-semana-de-cine-latinoamericano-en-buenos-aires'
HER='https://buenosairesherald.com/?p=1086999'
F=[]
def a(id,fecha,hora,titulo,sede,entrada,sinopsis,fuente,director='',extra='',ciclo=''):
    F.append(dict(id=id,fecha=fecha,hora=hora,titulo=titulo,director=director,extra=extra,ciclo=ciclo,sede=sede,entrada=entrada,sinopsis=sinopsis,fuente=fuente,foto='',credito_foto='',trailer=''))
FL='La película se anuncia en el grupo de WhatsApp del cineclub.'
# 28 nov
a('simon-1128','2026-11-28','17:00','Simón de la montaña','pl','libre','Un chico de 21 años encuentra su lugar entre amigos con discapacidad, y juntos se abren paso en un mundo que no está hecho para ellos.',NAC,'Federico Luis','','Miradas contemporáneas')
a('pappo-1128','2026-11-28','18:00','Algo ha cambiado: un viaje quijotesco al Pappo’s Blues','york','libre','Un documental sobre los orígenes del blues en castellano, con homenaje a Deacon Jones.',LUM,'','Documental')
a('mundo-brazos-1128','2026-11-28','18:00','El mundo en sus brazos','recoleta','reserva','Aventura clásica de Hollywood en el ciclo de cine del Recoleta.',NOR,'Raoul Walsh')
a('ivan-hadoum-1128','2026-11-28','18:00','Ivan & Hadoum','cc25','reserva','Presentan el director y el actor Silver Chicón.',NOR,'Ian de la Rosa','España','Muestra MASS: Málaga y San Sebastián')
a('piazzolla-1128','2026-11-28','','Piazzolla, los años del tiburón','borges','retiro','Retrato del compositor que cambió la música argentina.',NAC,'Daniel Rosenfeld','Documental')
a('jockey-1128','2026-11-28','19:00','El jockey','pl','libre','Un jockey famoso, más conocido por sus excesos que por su talento, desaparece de un hospital después de un accidente y deambula por Buenos Aires sin que nadie sepa quién es.',NAC,'Luis Ortega','','Miradas contemporáneas')
a('florida-1128','2026-11-28','20:00','Función del día','florida','libre',FL,HER)
a('alas-deseo-1128','2026-11-28','20:30','Las alas del deseo','york','libre','Un ángel recorre Berlín escuchando lo que piensa la gente y empieza a desear una vida humana.',LUM,'Wim Wenders','1987')
a('jaleos-1128','2026-11-28','21:00','Jaleos','cc25','reserva','Cierre de la muestra de cine español en Villa Urquiza.',NOR,'Isaki Lacuesta','Documental · España','Muestra MASS: Málaga y San Sebastián')
# 29 nov
for h in ['14:00','16:30']:
    a('grupo-1129-'+h[:2],'2026-11-29',h,'Grupo de familia','sarmiento','libre','Un profesor retirado vive entre libros y cuadros en un palacio romano, hasta que una familia excéntrica alquila el piso de arriba.',NAC,'Luchino Visconti','','Retrospectiva Visconti, con charla')
a('nino-1129','2026-11-29','15:00','Nino','pl','libre','Durante tres días, un joven que enfrenta un diagnóstico difícil recorre París con dos encargos de sus médicos que lo obligan a reencontrarse con el mundo.',NAC,'Pauline Loquès','97 min','Cine francés')
a('coyote-1129','2026-11-29','16:30','Coyote vs. Acme','munro','libre','Después de décadas sin atrapar al Correcaminos, el Coyote decide hacerle juicio a ACME.',LUM,'','Animación')
a('acusado-1129','2026-11-29','17:30','El acusado','pl','libre','Un abogado desencantado defiende a un hombre acusado de matar a su esposa y el caso lo arrastra a la noche del crimen.',NAC,'Daniel Auteuil','115 min','Cine francés')
a('host-1129','2026-11-29','18:00','The Host','pl','libre','Un monstruo sale del río Han y se lleva a una nena; su familia, pobre y desprolija, sale a buscarla.',NAC,'Bong Joon-ho','2006 · 120 min','Cine coreano')
a('vida-bella-1129','2026-11-29','18:00','La vida es bella','york','libre','Un padre usa el ingenio y el humor para proteger a su hijo en un campo de concentración.',LUM,'Roberto Benigni','1997')
a('subi-1129','2026-11-29','18:30','Subí que te llevo','munro','libre','Un cantante famoso se enamora de una chica que vive con su tío anticuado.',LUM)
a('piazzolla-1129','2026-11-29','','Piazzolla, los años del tiburón','borges','retiro','Retrato del compositor que cambió la música argentina.',NAC,'Daniel Rosenfeld','Documental')
a('huye-dia-1129','2026-11-29','19:00','Cuando huye el día','borges','retiro','Un profesor viejo y rígido viaja a Lund a recibir un homenaje y, en el camino, revisa su vida.',NAC,'Ingmar Bergman','1957','Ingmar Bergman: seis ensayos')
a('birmania-1129','2026-11-29','','Objetivo: Birmania','recoleta','reserva','Película de guerra de Raoul Walsh en el ciclo del Recoleta.',NOR,'Raoul Walsh','1945')
a('florida-1129','2026-11-29','20:00','Función del día','florida','libre',FL,HER)
a('dracula-1129','2026-11-29','20:30','Drácula','york','libre','El conde llega a Londres y el profesor Van Helsing sale a detenerlo.',LUM)
a('florida-1130','2026-11-30','20:00','Función del día','florida','libre',FL,HER)
a('nanawa-1201','2026-12-01','18:00','El príncipe de Nanawa','cc25','reserva','Primera película del ciclo de directoras en Villa Urquiza.',NOR,'','Documental','Identidades en tránsito: cine dirigido por mujeres')
a('florida-1201','2026-12-01','20:00','Función del día','florida','libre',FL,HER)
a('florida-1202','2026-12-02','20:00','Función del día','florida','libre',FL,HER)
a('hacer-libro-1203','2026-12-03','18:00','Hacer un libro','york','libre','Un laboratorio editorial hecho en 2025 por Ediciones Hora Mágica y el Centro de Día Senderos del Sembrador.',LUM,'','Documental')
a('one-piece-1203','2026-12-03','18:30','One Piece: la película','munro','libre','La tripulación del Sombrero de Paja conoce a Tobio, un chico que sueña con encontrar un tesoro.',LUM,'','Animación')
a('buda-1203','2026-12-03','19:00','Encuentro con un Buda','cc25','reserva','Segunda función del ciclo de directoras.',NOR,'','','Identidades en tránsito: cine dirigido por mujeres')
a('noche-1203','2026-12-03','19:00','La noche está marchándose ya','borges','retiro','Un proyectorista se muda a escondidas a un cine municipal venido abajo, junta una comunidad nocturna y pelea por quedarse cuando anuncian el cierre.',NAC,'Ezequiel Salinas y Ramiro Sonzini')
a('mejor-enemigo-1203','2026-12-03','20:30','Mi mejor enemigo','york','libre','La relación de amor y odio entre Werner Herzog y Klaus Kinski.',LUM,'Werner Herzog','1999 · Documental','Werner Herzog')
# 4-6 dic
a('cobra-verde-1204','2026-12-04','18:00','Cobra Verde','york','libre','Un aventurero brasileño sin un peso termina como traficante de esclavos en la costa africana.',LUM,'Werner Herzog','1987','Werner Herzog')
a('fitzcarraldo-1204','2026-12-04','20:30','Fitzcarraldo','york','libre','Un fanático de la ópera quiere construir un teatro en plena selva y para eso arrastra un barco por una montaña.',LUM,'Werner Herzog','1982','Werner Herzog')
a('festivalito-1-1205','2026-12-05','16:00','Festivalito de cine para infancias I','museocine','libre','Ocho cortos latinoamericanos para chicos y chicas, de Argentina, México, Brasil y Colombia.',SCL,'Varios','57 min','Semana de Cine Latinoamericano')
a('woyzeck-1205','2026-12-05','18:00','Woyzeck','york','libre','Un soldado pobre y frágil, humillado por todos, se hunde en los celos.',LUM,'Werner Herzog','1979','Werner Herzog')
a('rodrigo-d-1205','2026-12-05','18:00','Rodrigo D: No futuro','museocine','libre','Un chico de Medellín quiere ser baterista de punk en medio de la violencia de los barrios altos.',SCL,'Víctor Gaviria','Colombia · 1990 · 93 min','Semana de Cine Latinoamericano')
a('nosferatu-1205','2026-12-05','20:30','Nosferatu, el vampiro','york','libre','Herzog vuelve sobre el clásico mudo de Murnau con Klaus Kinski como el conde.',LUM,'Werner Herzog','1979','Werner Herzog')
a('festivalito-2-1206','2026-12-06','16:00','Festivalito de cine para infancias II','museocine','libre','Once cortos para chicos y chicas, casi todos argentinos.',SCL,'Varios','55 min','Semana de Cine Latinoamericano')
a('kiki-1206','2026-12-06','16:30','Kiki: entregas a domicilio','munro','libre','Una bruja de trece años se muda sola a una ciudad junto al mar y abre un servicio de reparto en escoba.',LUM,'Hayao Miyazaki','1989 · Animación')
a('cortos-vl-1-1206','2026-12-06','17:00','Programa de cortos I','york','libre','Cortos de realizadores de Vicente López.',LUM,'Varios')
a('hechizo-luna-1206','2026-12-06','18:00','Hechizo de luna','york','libre','Una contadora de Brooklyn se enamora del hermano de su prometido.',LUM,'Norman Jewison','1987')
a('guemes-1206','2026-12-06','18:00','Güemes, la tierra en armas','museocine','libre','La gesta de Martín Miguel de Güemes en el norte, proyectada en 35 mm.',SCL,'Leopoldo Torre Nilsson','140 min · 35 mm','Semana de Cine Latinoamericano')
a('muchacho-1206','2026-12-06','18:30','Muchacho','munro','libre','Una chica de la alta sociedad se enamora de un muchacho pobre de las islas.',LUM)
a('aguirre-1206','2026-12-06','20:30','Aguirre, la ira de Dios','york','libre','En 1560, una expedición española baja de los Andes por el Amazonas buscando El Dorado y se pierde en la locura de su jefe.',LUM,'Werner Herzog','1972','Werner Herzog')
# 9-13
a('cuento-latino-1209','2026-12-09','18:00','Un cuento latinoamericano','york','libre','Un experimento social de la época de Perón en un pueblo pensado como ideal.',LUM)
a('despabilate-1209','2026-12-09','20:30','Despabilate amor','york','libre','Un hombre reúne a sus amigos de juventud veinticinco años después. En 35 mm.',LUM,'Eliseo Subiela','1996 · 35 mm')
a('hornos-1210','2026-12-10','18:00','La hora de los hornos','york','libre','El documental político sobre neocolonialismo, violencia y liberación que marcó a una generación.',LUM,'Fernando Solanas y Octavio Getino','1968')
a('perfume-1210','2026-12-10','18:30','Perfume, una película de María Gabriela Epumer','munro','libre','Retrato de la guitarrista que atravesó el rock argentino de los ochenta y noventa.',LUM,'','Documental')
a('nube-1211','2026-12-11','18:00','La nube','york','libre','En una Buenos Aires donde llueve hace más de 1.600 días, un grupo de actores resiste el cierre de su teatro. En 35 mm.',LUM,'Fernando Solanas','1998 · 35 mm')
a('sur-1211','2026-12-11','20:30','Sur','york','libre','En 1983, al final de la dictadura, un hombre sale de la cárcel y recorre la noche de su barrio.',LUM,'Fernando Solanas','1988')
a('tres-deriva-1212','2026-12-12','18:00','Tres en la deriva del acto creativo','york','libre','Tres figuras de la cultura latinoamericana se encuentran como viejos amigos.',LUM)
a('viaje-1212','2026-12-12','20:30','El viaje','york','libre','Un chico de Tierra del Fuego sale a recorrer el continente en busca de su padre.',LUM,'Fernando Solanas','1992')
a('castillo-1213','2026-12-13','16:30','El castillo ambulante','munro','libre','Una joven hechizada con el cuerpo de una anciana busca refugio en el castillo de un mago.',LUM,'Hayao Miyazaki','2004 · Animación')
a('cortos-vl-2-1213','2026-12-13','17:00','Programa de cortos II','york','libre','Cortos de realizadores de Vicente López.',LUM,'Varios')
a('cuatro-bodas-1213','2026-12-13','18:00','Cuatro bodas y un funeral','york','libre','Un grupo de amigos solteros llega a la edad de los casamientos.',LUM,'Mike Newell','1994')
a('estacion-zombie-1213','2026-12-13','18:30','Estación zombie','munro','libre','Un brote zombie a bordo de un tren de Seúl a Busan.',LUM,'Yeon Sang-ho','2016')
a('beastie-1213','2026-12-13','20:30','Beastie Boys','york','libre','Documental sobre los tres integrantes de la banda.',LUM,'','Documental')
# 16-20
a('invierno-1216','2026-12-16','18:00','Si yo fuera el invierno mismo','york','libre','Cuatro amigos en una casa de campo apartada. Antes, el corto Juego vivo, filmado en 35 mm.',LUM,'Jazmín López')
a('leones-1216','2026-12-16','20:30','Leones','york','libre','Cinco amigos deambulan por un bosque. Antes, el corto Juego vivo, filmado en 35 mm.',LUM,'Jazmín López')
a('memoria-1217','2026-12-17','18:00','Memoria fotográfica','york','libre','Un fotógrafo intenta recuperar su pasión. Antes, el corto En el andén, de Mateo Garimberti.',LUM,'Pablo Pintor')
a('orgullo-1217','2026-12-17','18:30','Orgullo y prejuicio','munro','libre','Elizabeth Bennet conoce al rico y reservado señor Darcy.',LUM,'Joe Wright','2005')
a('machado-1217','2026-12-17','20:30','Machado','york','libre','Un cineasta filma a familiares que fueron actores en los años noventa.',LUM)
a('vencedores-1218','2026-12-18','18:00','Los vencedores','york','libre','Un director argentino busca las huellas que dejó la guerra de 1982.',LUM,'','Documental')
a('modelo73-1218','2026-12-18','20:30','Modelo 73','york','libre','La búsqueda de un verano divertido. Antes, el corto Leo 16.',LUM,'Rodrigo Moscoso')
a('pin-fartie-1219','2026-12-19','18:00','Pin de fartie','york','libre','Dos actores ensayan una obra vieja a la orilla de un lago.',LUM)
a('tren-fluvial-1219','2026-12-19','20:30','El tren fluvial','york','libre','Un chico de nueve años del interior se prepara como bailarín de malambo.',LUM)
a('toy-story-1220','2026-12-20','16:30','Toy Story 5','munro','libre','Buzz, Woody y sus amigos enfrentan un nuevo desafío.',LUM,'','Animación')
a('harry-sally-1220','2026-12-20','18:00','Cuando Harry conoció a Sally','york','libre','Dos amigos temen que acostarse juntos arruine la amistad.',LUM,'Rob Reiner','1989')
a('godzilla-1220','2026-12-20','18:30','Godzilla Minus Zero','munro','libre','En 1949, la familia Shikishima enfrenta una nueva amenaza.',LUM)
json.dump(F,open('public/data/funciones.json','w'),ensure_ascii=False,indent=1)
S={
'pl':dict(n='Palacio Libertad',b='Centro',z='CABA',d='Sarmiento 151',e='Sin reserva, por orden de llegada hasta llenar la sala.',u='https://palaciolibertad.gob.ar'),
'borges':dict(n='Centro Cultural Borges',b='Microcentro',z='CABA',d='Viamonte 525',e='Gratis. Las entradas se retiran en persona.',u='https://www.ccborges.org.ar'),
'york':dict(n='Cine York',b='Olivos',z='Conurbano',d='Juan Bautista Alberdi 895, Olivos',e='Entrada no arancelada, por orden de llegada.',u=LUM),
'munro':dict(n='Centro Cultural Munro',b='Munro',z='Conurbano',d='Vélez Sarsfield 4650, Munro',e='Gratis, por orden de llegada.',u=LUM),
'cc25':dict(n='Centro Cultural 25 de Mayo',b='Villa Urquiza',z='CABA',d='Av. Triunvirato 4444',e='Gratis. Reserva en la web del centro cultural o en boletería.',u='https://buenosaires.gob.ar/cultura/centro-cultural-25-de-mayo'),
'recoleta':dict(n='Centro Cultural Recoleta',b='Recoleta',z='CABA',d='Junín 1930',e='Gratis para argentinos y residentes. Reserva en Entradas BA.',u='https://www.centroculturalrecoleta.org'),
'sarmiento':dict(n='Museo Histórico Sarmiento',b='Belgrano',z='CABA',d='Cuba 2079',e='Sin reserva, por orden de llegada.',u=NAC),
'florida':dict(n='Cineclub Florida',b='Centro',z='CABA',d='La dirección se pasa por WhatsApp',e='Entrada libre. Funciones todos los días a las 20 (salvo durante festivales).',u=HER),
'museocine':dict(n='Museo del Cine Pablo Ducrós Hicken',b='La Boca',z='CABA',d='Av. Agustín R. Caffarena 51',e='Entrada libre y gratuita; las entradas se retiran minutos antes.',u='https://buenosaires.gob.ar/museodelcine'),
}
json.dump(S,open('public/data/sedes.json','w'),ensure_ascii=False,indent=1)
E={
'2026-11-28':['alas-deseo-1128','Ángeles que escuchan lo que piensa una ciudad entera, en una sala municipal de Olivos.'],
'2026-11-29':['huye-dia-1129','Un viejo profesor viaja a recibir un homenaje y se le cruza toda su vida. Bergman un domingo a las siete.'],
'2026-11-30':['florida-1130','Lunes. Casi todo cerrado, salvo una oficina del centro donde alguien prende el proyector a las ocho.'],
'2026-12-01':['nanawa-1201','Empieza un ciclo de películas dirigidas por mujeres en Villa Urquiza. Reservá en la web del centro cultural.'],
'2026-12-02':['florida-1202','Miércoles de cineclub: no se sabe qué película va hasta que la anuncian en el grupo. Ese es el juego.'],
'2026-12-03':['noche-1203','Un proyectorista se muda a un cine que van a cerrar. Una película sobre lo mismo que hace esta agenda.'],
'2026-12-04':['fitzcarraldo-1204','Un barco cruzando una montaña. El Cine York arranca su fin de semana Herzog con la imagen más loca del ciclo.'],
'2026-12-05':['rodrigo-d-1205','Medellín, punk y una juventud sin salida. Gaviria filmó con chicos de los barrios y nunca se olvidó.'],
'2026-12-06':['guemes-1206','Torre Nilsson en 35 mm, en el Museo del Cine, para cerrar la Semana de Cine Latinoamericano. Cine grande y gratis.'],
'2026-12-09':['despabilate-1209','Subiela en 35 mm: amigos que se reencuentran veinticinco años después, en la noche de un miércoles.'],
'2026-12-10':['hornos-1210','Cuatro horas que cambiaron el cine político. Gratis y en sala, como se vio por primera vez: entre muchos.'],
'2026-12-11':['nube-1211','Una Buenos Aires donde no para de llover y un teatro que no quiere cerrar. Solanas en 35 mm.'],
'2026-12-12':['viaje-1212','De Ushuaia al norte en bicicleta: Solanas atraviesa el continente con humor y bronca.'],
'2026-12-13':['castillo-1213','Miyazaki para el domingo en familia: un castillo que camina y una chica que se anima a todo.'],
'2026-12-16':['invierno-1216','Jazmín López, con su corto en 35 mm antes de la película. Doble programa en Olivos.'],
'2026-12-17':['memoria-1217','Un fotógrafo que perdió las ganas de mirar. Cine argentino nuevo en el York.'],
'2026-12-18':['vencedores-1218','Qué quedó de Malvinas en los que volvieron. Un documental para ver y conversar a la salida.'],
'2026-12-19':['tren-fluvial-1219','Un chico de nueve años que sueña con el malambo. Cine argentino chico y enorme.'],
'2026-12-20':['harry-sally-1220','Para cerrar el año del York con la pregunta de siempre: ¿se puede ser amigos?'],
}
json.dump(E,open('public/data/elegidas.json','w'),ensure_ascii=False,indent=1)
print(len(F),'funciones')
