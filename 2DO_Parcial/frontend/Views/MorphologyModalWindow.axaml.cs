using System;
using Avalonia.Controls;
using Avalonia.Interactivity;

namespace frontend.Views
{
    public partial class MorphologyModalWindow : Window
    {
        public event EventHandler<(int umbral, int kernel, int erode, int dilate)>? OnMorphologyChanged;

        private int _umbral = 128;
        private int _kernel = 3; // Kernel de morfología (3x3 por defecto)
        private int _erode = 1;
        private int _dilate = 1;

        public MorphologyModalWindow()
        {
            InitializeComponent();
        }

        public MorphologyModalWindow(int umbral, int kernel, int erode, int dilate) : this()
        {
            _umbral = umbral;
            _kernel = Math.Max(1, kernel % 2 != 0 ? kernel : kernel + 1);
            _erode = erode;
            _dilate = dilate;

            ActualizarValores();
        }

        private void BtnUmbralMenos_Click(object? sender, RoutedEventArgs e)
        {
            if (_umbral > 0) _umbral = Math.Max(0, _umbral - 5);
            ActualizarValores();
            DispararCambio();
        }

        private void BtnUmbralMas_Click(object? sender, RoutedEventArgs e)
        {
            if (_umbral < 255) _umbral = Math.Min(255, _umbral + 5);
            ActualizarValores();
            DispararCambio();
        }

        private void BtnKernelMenos_Click(object? sender, RoutedEventArgs e)
        {
            if (_kernel > 1)
            {
                _kernel -= 2;
                ActualizarValores();
                DispararCambio();
            }
        }

        private void BtnKernelMas_Click(object? sender, RoutedEventArgs e)
        {
            _kernel += 2;
            ActualizarValores();
            DispararCambio();
        }

        private void BtnErodeMenos_Click(object? sender, RoutedEventArgs e)
        {
            if (_erode > 0) _erode--;
            ActualizarValores();
            DispararCambio();
        }

        private void BtnErodeMas_Click(object? sender, RoutedEventArgs e)
        {
            _erode++;
            ActualizarValores();
            DispararCambio();
        }

        private void BtnDilateMenos_Click(object? sender, RoutedEventArgs e)
        {
            if (_dilate > 0) _dilate--;
            ActualizarValores();
            DispararCambio();
        }

        private void BtnDilateMas_Click(object? sender, RoutedEventArgs e)
        {
            _dilate++;
            ActualizarValores();
            DispararCambio();
        }

        private void ActualizarValores()
        {
            TxtUmbralVal.Text = _umbral.ToString();
            TxtKernelVal.Text = $"{_kernel} x {_kernel}";
            TxtErodeVal.Text = _erode.ToString();
            TxtDilateVal.Text = _dilate.ToString();
        }

        private void DispararCambio()
        {
            OnMorphologyChanged?.Invoke(this, (_umbral, _kernel, _erode, _dilate));
        }

        private void BtnCerrar_Click(object? sender, RoutedEventArgs e)
        {
            Close();
        }
    }
}
