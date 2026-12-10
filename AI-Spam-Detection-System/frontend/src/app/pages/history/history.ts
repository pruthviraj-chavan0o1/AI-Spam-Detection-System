
import {
  Component,
  OnInit,
  ChangeDetectorRef
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-history',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './history.html',
  styleUrl: './history.css'
})
export class History implements OnInit {

  emails: any[] = [];
  loading = false;
  error = '';

  private apiUrl = 'http://localhost:5000/api/gmail/history';

  constructor(
    private http: HttpClient,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {
    this.loadHistory();
  }

  get totalSpam(): number {
    return this.emails.filter(
      e => e.prediction === 'spam'
    ).length;
  }

  get totalNotSpam(): number {
    return this.emails.filter(
      e => e.prediction === 'not_spam'
    ).length;
  }

  get totalReview(): number {
    return this.emails.filter(
      e => e.prediction === 'review_required'
    ).length;
  }

  loadHistory(): void {

    this.loading = true;
    this.error = '';

    this.http.get<any>(
      this.apiUrl,
      { withCredentials: true }
    ).subscribe({

      next: (response) => {

        this.emails = response.emails || [];
        this.loading = false;

        this.cdr.detectChanges();

      },

      error: (err) => {

        this.error = err.error?.error ||
          'Unable to load classification history.';

        this.loading = false;

        this.cdr.detectChanges();

      }

    });
  }

  getLabel(prediction: string): string {
    if (prediction === 'spam') return 'Spam';
    if (prediction === 'not_spam') return 'Not Spam';
    return 'Review Required';
  }

  getClass(prediction: string): string {
    if (prediction === 'spam') return 'spam';
    if (prediction === 'not_spam') return 'safe';
    return 'review';
  }

  getConfidence(value: number): number {
    const confidence = Number(value);

    if (!Number.isFinite(confidence)) {
      return 0;
    }

    return Math.max(0, Math.min(100, confidence));
  }
}
