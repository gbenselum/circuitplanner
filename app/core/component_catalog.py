"""Catalog of ~100 most common electronic components for audio/pedal/general electronics."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CommonDevice:
    part_number: str
    category: str  # "resistor", "diode", "transistor", "capacitor", "electrolytic", "ic"
    package: str
    value_or_spec: str
    visual_hint: str


# ~100 most common devices across resistors, diodes, transistors, capacitors, electrolytics & ICs
COMMON_DEVICES: list[CommonDevice] = [
    # --- Resistencias comunes (E12/E24 más usadas) [20] ---
    CommonDevice("R_100R", "resistor", "Axial 1/4W", "100 Ω", "Marrón-Negro-Marrón"),
    CommonDevice("R_220R", "resistor", "Axial 1/4W", "220 Ω", "Rojo-Rojo-Marrón"),
    CommonDevice("R_330R", "resistor", "Axial 1/4W", "330 Ω", "Naranja-Naranja-Marrón"),
    CommonDevice("R_470R", "resistor", "Axial 1/4W", "470 Ω", "Amarillo-Violeta-Marrón"),
    CommonDevice("R_1K", "resistor", "Axial 1/4W", "1 kΩ", "Marrón-Negro-Rojo"),
    CommonDevice("R_2K2", "resistor", "Axial 1/4W", "2.2 kΩ", "Rojo-Rojo-Rojo"),
    CommonDevice("R_3K3", "resistor", "Axial 1/4W", "3.3 kΩ", "Naranja-Naranja-Rojo"),
    CommonDevice("R_4K7", "resistor", "Axial 1/4W", "4.7 kΩ", "Amarillo-Violeta-Rojo"),
    CommonDevice("R_10K", "resistor", "Axial 1/4W", "10 kΩ", "Marrón-Negro-Naranja"),
    CommonDevice("R_15K", "resistor", "Axial 1/4W", "15 kΩ", "Marrón-Verde-Naranja"),
    CommonDevice("R_22K", "resistor", "Axial 1/4W", "22 kΩ", "Rojo-Rojo-Naranja"),
    CommonDevice("R_33K", "resistor", "Axial 1/4W", "33 kΩ", "Naranja-Naranja-Naranja"),
    CommonDevice("R_47K", "resistor", "Axial 1/4W", "47 kΩ", "Amarillo-Violeta-Naranja"),
    CommonDevice("R_68K", "resistor", "Axial 1/4W", "68 kΩ", "Azul-Gris-Naranja"),
    CommonDevice("R_100K", "resistor", "Axial 1/4W", "100 kΩ", "Marrón-Negro-Amarillo"),
    CommonDevice("R_220K", "resistor", "Axial 1/4W", "220 kΩ", "Rojo-Rojo-Amarillo"),
    CommonDevice("R_330K", "resistor", "Axial 1/4W", "330 kΩ", "Naranja-Naranja-Amarillo"),
    CommonDevice("R_470K", "resistor", "Axial 1/4W", "470 kΩ", "Amarillo-Violeta-Amarillo"),
    CommonDevice("R_1M", "resistor", "Axial 1/4W", "1 MΩ", "Marrón-Negro-Verde"),
    CommonDevice("R_2M2", "resistor", "Axial 1/4W", "2.2 MΩ", "Rojo-Rojo-Verde"),

    # --- Diodos comunes [16] ---
    CommonDevice("1N4148", "diode", "DO-35", "Switching 100V 200mA", "Vidrio naranja/rojo con banda negra"),
    CommonDevice("1N914", "diode", "DO-35", "Switching 100V 200mA", "Vidrio naranja con banda negra"),
    CommonDevice("1N4001", "diode", "DO-41", "Rectifier 50V 1A", "Cilindro negro con banda gris/plata"),
    CommonDevice("1N4004", "diode", "DO-41", "Rectifier 400V 1A", "Cilindro negro con banda gris/plata"),
    CommonDevice("1N4007", "diode", "DO-41", "Rectifier 1000V 1A", "Cilindro negro con banda gris/plata"),
    CommonDevice("1N5817", "diode", "DO-41", "Schottky 20V 1A", "Cilindro negro con banda plata"),
    CommonDevice("1N5819", "diode", "DO-41", "Schottky 40V 1A", "Cilindro negro con banda plata"),
    CommonDevice("BAT41", "diode", "DO-35", "Schottky 100V 100mA", "Vidrio pequeño con banda"),
    CommonDevice("BAT46", "diode", "DO-35", "Schottky 100V 150mA", "Vidrio pequeño con banda"),
    CommonDevice("1N34A", "diode", "DO-7", "Germanium Diode", "Vidrio transparente/amarillo"),
    CommonDevice("1N270", "diode", "DO-7", "Germanium Diode", "Vidrio con banda"),
    CommonDevice("1N4733A", "diode", "DO-41", "Zener 5.1V 1W", "Vidrio/negro con banda"),
    CommonDevice("1N4739A", "diode", "DO-41", "Zener 9.1V 1W", "Vidrio/negro con banda"),
    CommonDevice("LED_RED_5MM", "diode", "T-1 3/4", "LED Rojo 5mm", "Cúpula roja translúcida"),
    CommonDevice("LED_GRN_5MM", "diode", "T-1 3/4", "LED Verde 5mm", "Cúpula verde translúcida"),
    CommonDevice("LED_BLU_5MM", "diode", "T-1 3/4", "LED Azul 5mm", "Cúpula azul translúcida"),

    # --- Transistores comunes [24] ---
    CommonDevice("2N3904", "transistor", "TO-92", "NPN General Purpose", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("2N3906", "transistor", "TO-92", "PNP General Purpose", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("2N2222", "transistor", "TO-92", "NPN Switching 800mA", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("2N5088", "transistor", "TO-92", "NPN High Gain Low Noise", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("2N5089", "transistor", "TO-92", "NPN High Gain", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("BC547", "transistor", "TO-92", "NPN General Purpose", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("BC548", "transistor", "TO-92", "NPN General Purpose", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("BC549", "transistor", "TO-92", "NPN Low Noise", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("BC550", "transistor", "TO-92", "NPN Low Noise", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("BC557", "transistor", "TO-92", "PNP General Purpose", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("BC337", "transistor", "TO-92", "NPN 800mA", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("BC327", "transistor", "TO-92", "PNP 800mA", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("MPSA18", "transistor", "TO-92", "NPN Ultra High Gain", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("MPSA13", "transistor", "TO-92", "NPN Darlington", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("J201", "transistor", "TO-92", "N-Ch JFET", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("2N5457", "transistor", "TO-92", "N-Ch JFET", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("2N5458", "transistor", "TO-92", "N-Ch JFET", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("MPF102", "transistor", "TO-92", "N-Ch JFET RF/Audio", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("BS170", "transistor", "TO-92", "N-Ch MOSFET 60V", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("2N7000", "transistor", "TO-92", "N-Ch MOSFET 60V", "Encapsulado negro D-shape 3 pines"),
    CommonDevice("TIP31C", "transistor", "TO-220", "NPN Power 3A", "Cuerpo negro con tab metálico"),
    CommonDevice("TIP32C", "transistor", "TO-220", "PNP Power 3A", "Cuerpo negro con tab metálico"),
    CommonDevice("IRF540N", "transistor", "TO-220", "N-Ch Power MOSFET", "Cuerpo negro con tab metálico"),
    CommonDevice("LM7805", "transistor", "TO-220", "Regulador +5V", "Cuerpo negro con tab metálico"),

    # --- Capacitores cerámicos y poliéster/film [20] ---
    CommonDevice("C_22pF", "capacitor", "Ceramic Disc", "22 pF", "Lenteja naranja/amarilla"),
    CommonDevice("C_47pF", "capacitor", "Ceramic Disc", "47 pF", "Lenteja naranja/amarilla"),
    CommonDevice("C_100pF", "capacitor", "Ceramic Disc", "100 pF", "Lenteja naranja/amarilla"),
    CommonDevice("C_220pF", "capacitor", "Ceramic Disc", "220 pF", "Lenteja naranja/amarilla"),
    CommonDevice("C_470pF", "capacitor", "Ceramic Disc", "470 pF", "Lenteja naranja/amarilla"),
    CommonDevice("C_1nF", "capacitor", "Film / Ceramic", "1 nF (102)", "Caja amarilla/roja o lenteja"),
    CommonDevice("C_2n2", "capacitor", "Film Box", "2.2 nF (222)", "Caja poliéster amarilla/roja"),
    CommonDevice("C_4n7", "capacitor", "Film Box", "4.7 nF (472)", "Caja poliéster amarilla/roja"),
    CommonDevice("C_10nF", "capacitor", "Film Box", "10 nF (103)", "Caja poliéster amarilla/roja"),
    CommonDevice("C_22nF", "capacitor", "Film Box", "22 nF (223)", "Caja poliéster amarilla/roja"),
    CommonDevice("C_33nF", "capacitor", "Film Box", "33 nF (333)", "Caja poliéster amarilla/roja"),
    CommonDevice("C_47nF", "capacitor", "Film Box", "47 nF (473)", "Caja poliéster amarilla/roja"),
    CommonDevice("C_68nF", "capacitor", "Film Box", "68 nF (683)", "Caja poliéster amarilla/roja"),
    CommonDevice("C_100nF", "capacitor", "Film / MLCC", "100 nF (104)", "Caja poliéster amarilla/azul o MLCC"),
    CommonDevice("C_220nF", "capacitor", "Film Box", "220 nF (224)", "Caja poliéster amarilla/roja"),
    CommonDevice("C_470nF", "capacitor", "Film Box", "470 nF (474)", "Caja poliéster amarilla/roja"),
    CommonDevice("C_1uF_FILM", "capacitor", "Film Box", "1 µF (105)", "Caja poliéster grande"),
    CommonDevice("C_100nF_MLCC", "capacitor", "MLCC", "100 nF", "Pequeño bloque amarillo/azul"),
    CommonDevice("C_10nF_GREENCAP", "capacitor", "Mylar", "10 nF", "Gota verde mylar"),
    CommonDevice("C_47nF_GREENCAP", "capacitor", "Mylar", "47 nF", "Gota verde mylar"),

    # --- Capacitores electrolíticos [14] ---
    CommonDevice("E_1uF", "electrolytic", "Radial 5mm", "1 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_2u2", "electrolytic", "Radial 5mm", "2.2 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_4u7", "electrolytic", "Radial 5mm", "4.7 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_10uF", "electrolytic", "Radial 5mm", "10 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_22uF", "electrolytic", "Radial 5mm", "22 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_47uF", "electrolytic", "Radial 5-6mm", "47 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_100uF", "electrolytic", "Radial 6-8mm", "100 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_220uF", "electrolytic", "Radial 8mm", "220 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_470uF", "electrolytic", "Radial 10mm", "470 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_1000uF", "electrolytic", "Radial 10-12mm", "1000 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_2200uF", "electrolytic", "Radial 13mm", "2200 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_4700uF", "electrolytic", "Radial 16mm", "4700 µF", "Cilindro oscuro con tapa aluminio y banda -"),
    CommonDevice("E_10uF_BP", "electrolytic", "Radial Bipolar", "10 µF NP", "Cilindro verde/azul sin banda -"),
    CommonDevice("E_47uF_BP", "electrolytic", "Radial Bipolar", "47 µF NP", "Cilindro verde/azul sin banda -"),

    # --- ICs comunes (DIP-8 / DIP-14 / DIP-16) [6] ---
    CommonDevice("TLC071", "ic", "DIP-8", "OpAmp Low Noise", "DIP-8 negro con muesca"),
    CommonDevice("TL071", "ic", "DIP-8", "JFET OpAmp Single", "DIP-8 negro con muesca"),
    CommonDevice("TL072", "ic", "DIP-8", "JFET OpAmp Dual", "DIP-8 negro con muesca"),
    CommonDevice("NE5532", "ic", "DIP-8", "Audio OpAmp Dual", "DIP-8 negro con muesca"),
    CommonDevice("LM358", "ic", "DIP-8", "Dual OpAmp", "DIP-8 negro con muesca"),
    CommonDevice("NE555", "ic", "DIP-8", "Timer", "DIP-8 negro con muesca"),
]


def get_devices_by_category(category: str) -> list[CommonDevice]:
    return [d for d in COMMON_DEVICES if d.category == category]
