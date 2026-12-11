using System;
using Avalonia.Controls;
using Avalonia.Interactivity;

namespace frontend.Views
{
    public partial class KernelModalWindow : Window
    {
        public event EventHandler<int>? OnKernelApplied;

        private int _kernel = 1;

        public KernelModalWindow()
        {
            InitializeComponent();
        }

        public KernelModalWindow(int currentKernel) : this()
        {
            _kernel = Math.Max(1, currentKernel % 2 != 0 ? currentKernel : currentKernel + 1);
            ActualizarDisplay();
        }

        private void BtnMenosKernel_Click(object? sender, RoutedEventArgs e)
        {
            if (_kernel > 1)
            {
                _kernel -= 2; // Siempre impar: 5 -> 3 -> 1
                ActualizarDisplay();
            }
        }

        private void BtnMasKernel_Click(object? sender, RoutedEventArgs e)
        {
            _kernel += 2; // Siempre impar: 1 -> 3 -> 5 -> 7 -> 9 -> 11...
                ActualizarDisplay();
        }

        private void ActualizarDisplay()
        {
            TxtKernelDisplay.Text = $"{_kernel} x {_kernel}";
        }

        private void BtnAplicar_Click(object? sender, RoutedEventArgs e)
        {
            // Solo al presionar "Aplicar" se dispara el evento con el kernel seleccionado
            OnKernelApplied?.Invoke(this, _kernel);
            Close();
        }
    }
}
