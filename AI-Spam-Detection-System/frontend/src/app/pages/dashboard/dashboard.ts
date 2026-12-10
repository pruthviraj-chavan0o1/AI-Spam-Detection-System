
import {
  Component,
  OnInit,
  ChangeDetectorRef,
  inject
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { Api } from '../../core/api';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.css'
})
export class Dashboard implements OnInit {

  private api = inject(Api);
  private http = inject(HttpClient);
  private cdr = inject(ChangeDetectorRef);

  backendStatus = 'Checking...';

  error = '';
  lastResponse = 'Waiting for API response';

  totalEmails = 0;
  spamDetected = 0;
  notSpam = 0;

  loadingStats = false;
  statsError = '';

  private historyUrl = 'http://localhost:5000/api/gmail/history';

  ngOnInit(): void {
    this.checkBackendConnection();
    this.loadDashboardStats();
  }

  checkBackendConnection(): void {

    this.backendStatus = 'Checking...';
    this.error = '';

    this.api.checkHealth().subscribe({

      next: (response: any) => {

        console.log('Health response:', response);

        this.lastResponse = JSON.stringify(response);

        if (response.status === 'healthy' && response.model_loaded) {
          this.backendStatus = 'Connected';
        } else if (response.status === 'healthy') {
          this.backendStatus = 'Connected, but model is not loaded';
        } else {
          this.backendStatus = 'Responding';
        }

        this.cdr.detectChanges();
      },

      error: (err: any) => {

        console.error('Health API error:', err);

        this.backendStatus = 'Disconnected';

        this.error =
          `API request failed: ${err.status ?? 'unknown'} ` +
          `${err.statusText ?? ''}`;

        this.cdr.detectChanges();
      }

    });
  }

  loadDashboardStats(): void {

    this.loadingStats = true;
    this.statsError = '';

    this.http.get<any>(this.historyUrl, {
      withCredentials: true
    }).subscribe({

      next: (response: any) => {

        const emails = response.emails || [];

        this.totalEmails = emails.length;

        this.spamDetected = emails.filter(
          (email: any) => email.prediction === 'spam'
        ).length;

        this.notSpam = emails.filter(
          (email: any) => email.prediction === 'not_spam'
        ).length;

        this.loadingStats = false;

        console.log('Dashboard statistics:', {
          total: this.totalEmails,
          spam: this.spamDetected,
          notSpam: this.notSpam
        });

        this.cdr.detectChanges();
      },

      error: (err: any) => {

        console.error('Dashboard history error:', err);

        this.statsError =
          err.error?.error ||
          'Unable to load dashboard statistics.';

        this.loadingStats = false;

        this.cdr.detectChanges();
      }

    });
  }

  refreshDashboard(): void {

    this.checkBackendConnection();
    this.loadDashboardStats();

  }

}
