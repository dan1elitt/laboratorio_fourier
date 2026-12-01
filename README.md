# laboratorio_fourier

Interfaz en Python para el laboratorio de Señales y Sistemas I de la Universidad Nacional de Colombia. Permite comparar la serie de Fourier con la FFT de tres señales del taller: una onda cuadrada, una triangular y un tren de pulsos.

Cómo ejecutarlo

Desde la carpeta del proyecto, con el entorno virtual activo, ejecuta en PowerShell:

python -m pip install -r requirements.txt
python laboratorio_fourier.py

Qué se puede probar

En Señales y armónicos, deja la frecuencia en 1000 Hz y la amplitud en 4 Vpp para ver los datos de LTspice del informe junto a la teoría y la FFT. Si cambias esos parámetros, la interfaz recalcula la señal y su espectro.

Para reproducir la prueba del ciclo de trabajo, selecciona Tren de pulsos. Al pasar del 25 % al 20 %, el valor medio baja de 1 V a 0,8 V. En la tabla también se ve cómo el primer armónico de amplitud cero pasa del cuarto al quinto.

En Fenómeno de Gibbs puedes reconstruir la onda cuadrada hasta el armónico 3, 15 o 99. Fíjate en el borde del pulso: al aumentar el orden, el sobrepico se concentra cerca del salto y sigue siendo visible.

![alt text](image.png)
![alt text](image-1.png)
