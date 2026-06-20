:- encoding(utf8).

% ==================== BASE DE CONHECIMENTO ====================
% material_reciclavel(Material, Categoria, Reciclavel)
material_reciclavel('PET', 'Garrafa', reciclavel).
material_reciclavel('Alumínio', 'Lata', reciclavel).
material_reciclavel('Desconhecido', 'Outro', nao_reciclavel).

% fator_impacto(Material, CO2_por_kg, Agua_por_kg, Energia_por_kg, Petroleo_por_kg)
fator_impacto('PET', 3.2, 7.2, 3.6, 0.45).
fator_impacto('Alumínio', 8.5, 15.0, 12.0, 0.8).
fator_impacto('Desconhecido', 2.5, 5.0, 2.5, 0.3).

% ==================== REGRAS DE DECISÃO ====================

% pode_reciclar(+Material) - verdadeiro se o material for reciclável
pode_reciclar(Material) :-
    material_reciclavel(Material, _, reciclavel).

% destino_recomendado(+Material, -CodigoDestino)
% Devolve um código simples (sem acentos); o texto a mostrar ao
% utilizador é resolvido no lado Python, para evitar problemas de
% codificação de caracteres acentuados ao atravessar o pyswip no Windows.
destino_recomendado('PET', reciclagem_plasticos).
destino_recomendado('Alumínio', fundicao_aluminio).
destino_recomendado(Material, triagem_manual) :-
    Material \== 'PET',
    Material \== 'Alumínio'.

% impacto_ambiental(+Material, +PesoKg, -CO2, -Agua, -Energia, -Petroleo)
impacto_ambiental(Material, PesoKg, CO2, Agua, Energia, Petroleo) :-
    fator_impacto(Material, FatorCO2, FatorAgua, FatorEnergia, FatorPetroleo),
    CO2 is PesoKg * FatorCO2,
    Agua is PesoKg * FatorAgua,
    Energia is PesoKg * FatorEnergia,
    Petroleo is PesoKg * FatorPetroleo.
impacto_ambiental(Material, PesoKg, CO2, Agua, Energia, Petroleo) :-
    \+ fator_impacto(Material, _, _, _, _),
    fator_impacto('Desconhecido', FatorCO2, FatorAgua, FatorEnergia, FatorPetroleo),
    CO2 is PesoKg * FatorCO2,
    Agua is PesoKg * FatorAgua,
    Energia is PesoKg * FatorEnergia,
    Petroleo is PesoKg * FatorPetroleo.
