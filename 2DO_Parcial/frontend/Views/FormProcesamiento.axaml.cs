using System;
using System.IO;
using System.Collections.Generic;
using System.Threading.Tasks;
using Avalonia.Controls;
using Avalonia.Interactivity;
using Avalonia.Media.Imaging;
using frontend.Helpers;

namespace frontend.Views
{
    public partial class FormProcesamiento : UserControl
    {
        private readonly string _imagePath;
        private int _idImagenOriginal = 0;
        private byte[]? _originalBytes;
        private byte[]? _currentProcessedBytes;
        private byte[]? _preBinaryBaseBytes; // Imagen base previa a la binarización para permitir variar el umbral

        private int _kernelSize = 3;
        private int _umbral = 128;
        private int _kernelMorphology = 3;
        private int _erode = 1;
        private int _dilate = 1;

        private string _ultimoFiltro = "Original";
        private string _algoritmoActual = "Ninguno";
        private string _contenidoResultado = "Sin análisis ejecutado";
        private readonly List<string> _pipelinePasos = new();

        public FormProcesamiento()
        {
            InitializeComponent();
            _imagePath = string.Empty;
        }

        public FormProcesamiento(string imagePath, int idImagenOriginal = 0) : this()
        {
            _imagePath = imagePath;
            _idImagenOriginal = idImagenOriginal;

            if (!string.IsNullOrEmpty(_imagePath) && File.Exists(_imagePath))
            {
                _originalBytes = File.ReadAllBytes(_imagePath);
                _currentProcessedBytes = _originalBytes;

                using var stream = new MemoryStream(_currentProcessedBytes);
                ImgDisplay.Source = new Bitmap(stream);
                ActualizarHistorial();
            }
        }

        #region PreProcess: Filtros

        // Grupo 1: Blur, GaussBlur, Filter2D -> Al seleccionar, abre ventana para elegir Kernel
        private void CmbBlur_SelectionChanged(object? sender, SelectionChangedEventArgs e)
        {
            if (CmbBlur.SelectedItem is ComboBoxItem item && item.Content is string filtro)
            {
                AbrirModalKernelParaFiltro(filtro);
            }
        }

        // Grupo 2: Sobel, Laplacian, Canny, Substract -> Al seleccionar, abre ventana para elegir Kernel
        private void CmbBordes_SelectionChanged(object? sender, SelectionChangedEventArgs e)
        {
            if (CmbBordes.SelectedItem is ComboBoxItem item && item.Content is string filtro)
            {
                AbrirModalKernelParaFiltro(filtro);
            }
        }

        // Grupo 3: Binary -> Al seleccionar, guarda la base previa a binarizar, habilita el botón BTN y aplica umbral
        private async void CmbBinary_SelectionChanged(object? sender, SelectionChangedEventArgs e)
        {
            if (CmbBinary.SelectedItem != null && _currentProcessedBytes != null)
            {
                // Guardamos el fotograma previo para que los cambios de umbral operen sobre esta base
                _preBinaryBaseBytes = (byte[])_currentProcessedBytes.Clone();
                BtnMorphology.IsEnabled = true;
                await AplicarFiltroAcumulativoAsync("Binary");
            }
        }

        private void AbrirModalKernelParaFiltro(string filtro)
        {
            var topLevel = TopLevel.GetTopLevel(this);
            if (topLevel is Window window)
            {
                var modal = new KernelModalWindow(_kernelSize);
                modal.OnKernelApplied += async (s, k) =>
                {
                    _kernelSize = k;
                    await AplicarFiltroAcumulativoAsync(filtro);
                };
                modal.ShowDialog(window);
            }
        }

        private void AbrirModalMorphology()
        {
            var topLevel = TopLevel.GetTopLevel(this);
            if (topLevel is Window window)
            {
                var modal = new MorphologyModalWindow(_umbral, _kernelMorphology, _erode, _dilate);
                modal.OnMorphologyChanged += async (s, args) =>
                {
                    _umbral = args.umbral;
                    _kernelMorphology = args.kernel;
                    _erode = args.erode;
                    _dilate = args.dilate;

                    await AplicarFiltroAcumulativoAsync("Binary");
                };
                modal.ShowDialog(window);
            }
        }

        private async Task AplicarFiltroAcumulativoAsync(string filtro)
        {
            if (_currentProcessedBytes == null) return;

            // Si es Binary y ya tenemos una imagen base guardada, binarizar siempre desde la imagen base
            byte[] bytesEntrada = (filtro == "Binary" && _preBinaryBaseBytes != null) 
                ? _preBinaryBaseBytes 
                : _currentProcessedBytes;

            int kEfectivo = filtro == "Binary" ? _kernelMorphology : _kernelSize;
            TxtStatus.Text = $"Estado: Aplicando {filtro} ({kEfectivo}x{kEfectivo}, U:{_umbral})...";

            byte[]? nuevosBytes = await ApiService.PreprocesarBytesAsync(
                bytesEntrada, filtro, kEfectivo, _umbral, _erode, _dilate);

            if (nuevosBytes != null && nuevosBytes.Length > 0)
            {
                _currentProcessedBytes = nuevosBytes;
                _ultimoFiltro = filtro;

                if (filtro == "Binary")
                {
                    // Reemplazar o actualizar el paso Binary en el historial para no saturarlo al mover el umbral
                    int idxBinary = _pipelinePasos.FindLastIndex(p => p.StartsWith("Binary"));
                    string desc = $"Binary (U:{_umbral}, K:{_kernelMorphology}, E:{_erode}, D:{_dilate})";
                    if (idxBinary >= 0)
                    {
                        _pipelinePasos[idxBinary] = desc;
                    }
                    else
                    {
                        _pipelinePasos.Add(desc);
                    }
                }
                else
                {
                    // Si se aplica un filtro no binario (ej. otro blur o gradiente), se resetea la base previa
                    _preBinaryBaseBytes = null;
                    _pipelinePasos.Add($"{filtro} ({kEfectivo}x{kEfectivo})");
                }

                using var ms = new MemoryStream(_currentProcessedBytes);
                ImgDisplay.Source = new Bitmap(ms);

                ActualizarHistorial();
                TxtStatus.Text = $"Estado: {filtro} aplicado sobre la imagen";

                // Si hay un algoritmo seleccionado actualmente, reejecutarlo sobre el nuevo resultado
                if (_algoritmoActual != "Ninguno")
                {
                    await EjecutarAlgoritmoAsync();
                }
            }
            else
            {
                TxtStatus.Text = "Estado: Error al aplicar filtro en el backend";
            }
        }

        private void ActualizarHistorial()
        {
            if (_pipelinePasos.Count == 0)
            {
                TxtHistorialFiltros.Text = "Pipeline: Foto original";
            }
            else
            {
                TxtHistorialFiltros.Text = "Pipeline: " + string.Join(" ➔ ", _pipelinePasos);
            }
        }

        private void BtnReset_Click(object? sender, RoutedEventArgs e)
        {
            if (_originalBytes != null)
            {
                _currentProcessedBytes = _originalBytes;
                _preBinaryBaseBytes = null;
                _pipelinePasos.Clear();
                _ultimoFiltro = "Original";
                _kernelSize = 3;
                _umbral = 128;
                _kernelMorphology = 3;
                _erode = 1;
                _dilate = 1;

                // Reiniciar combos de preprocesamiento
                CmbBlur.SelectedIndex = -1;
                CmbBordes.SelectedIndex = -1;
                CmbBinary.SelectedIndex = -1;
                BtnMorphology.IsEnabled = false;

                // Reiniciar selección de algoritmos a "sin selección"
                CmbAlgoritmos.SelectedIndex = -1;
                _algoritmoActual = "Ninguno";
                _contenidoResultado = "Sin análisis ejecutado";
                TxtResultadoAlgoritmo.Text = _contenidoResultado;

                using var ms = new MemoryStream(_currentProcessedBytes);
                ImgDisplay.Source = new Bitmap(ms);

                ActualizarHistorial();
                TxtStatus.Text = "Estado: Imagen restablecida a la foto original";
            }
        }

        #endregion

        #region Botones BTN manuales (Kernel y Morphology)

        private void BtnKernel_Click(object? sender, RoutedEventArgs e)
        {
            AbrirModalKernelParaFiltro(_ultimoFiltro != "Original" && _ultimoFiltro != "Binary" ? _ultimoFiltro : "GaussBlur");
        }

        // El botón [BTN] de Binary abre la ventana de Morphology
        private void BtnMorphology_Click(object? sender, RoutedEventArgs e)
        {
            AbrirModalMorphology();
        }

        #endregion

        #region Algoritmos: Blobs, Bordes, OCR, QR

        private async void CmbAlgoritmos_SelectionChanged(object? sender, SelectionChangedEventArgs e)
        {
            if (CmbAlgoritmos.SelectedItem is ComboBoxItem item && item.Content is string algoritmo)
            {
                _algoritmoActual = algoritmo;
                await EjecutarAlgoritmoAsync();
            }
        }

        private async Task EjecutarAlgoritmoAsync()
        {
            if (_currentProcessedBytes == null) return;

            TxtStatus.Text = $"Estado: Ejecutando {_algoritmoActual} sobre la imagen actual...";

            var (exito, resultado, imgSalida) = await ApiService.EjecutarAlgoritmoAsync(
                _currentProcessedBytes, _algoritmoActual);

            if (exito)
            {
                _contenidoResultado = resultado;
                TxtResultadoAlgoritmo.Text = resultado;

                if (imgSalida != null && imgSalida.Length > 0)
                {
                    _currentProcessedBytes = imgSalida;
                    using var ms = new MemoryStream(imgSalida);
                    ImgDisplay.Source = new Bitmap(ms);
                }

                _pipelinePasos.Add($"Algoritmo: {_algoritmoActual}");
                ActualizarHistorial();
                TxtStatus.Text = $"Estado: {_algoritmoActual} ejecutado con éxito";
            }
            else
            {
                TxtStatus.Text = $"Estado: Error al ejecutar {_algoritmoActual}";
            }
        }

        #endregion

        #region Guardar SQL y Consultar

        private async void BtnGuardarSQL_Click(object? sender, RoutedEventArgs e)
        {
            if (_currentProcessedBytes == null)
            {
                TxtStatus.Text = "Estado: No hay imagen procesada para guardar";
                return;
            }

            TxtStatus.Text = "Estado: Guardando en PostgreSQL...";
            BtnGuardarSQL.IsEnabled = false;

            try
            {
                int idUsuario = UserSession.IdUsuario > 0 ? UserSession.IdUsuario : 1;
                int kUsado = _ultimoFiltro == "Binary" ? _kernelMorphology : _kernelSize;
                string kernelStr = $"{kUsado}x{kUsado}";
                string nombreArchivo = !string.IsNullOrEmpty(_imagePath) ? Path.GetFileName(_imagePath) : "capture.png";

                var (exito, mensaje, idImgGuardada) = await ApiService.GuardarEnSQLAsync(
                    idUsuario,
                    _ultimoFiltro == "Original" ? "GaussBlur" : _ultimoFiltro,
                    kernelStr,
                    _umbral,
                    _erode,
                    _dilate,
                    _algoritmoActual == "Ninguno" ? "Blobs" : _algoritmoActual,
                    _contenidoResultado,
                    _currentProcessedBytes,
                    _idImagenOriginal,
                    nombreArchivo,
                    _originalBytes
                );

                if (idImgGuardada > 0)
                {
                    _idImagenOriginal = idImgGuardada;
                }

                TxtStatus.Text = $"Estado: {mensaje}";
            }
            finally
            {
                BtnGuardarSQL.IsEnabled = true;
            }
        }

        private void BtnConsultar_Click(object? sender, RoutedEventArgs e)
        {
            MainWindow.Instance?.NavigateTo(new FormConsulta(_imagePath, _idImagenOriginal));
        }

        private void BtnVolverCaptura_Click(object? sender, RoutedEventArgs e)
        {
            MainWindow.Instance?.NavigateTo(new FormCaptura());
        }

        #endregion
    }
}
